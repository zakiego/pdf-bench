#!/usr/bin/env perl
# Perl adapters. The first argument picks the library. See bench/PROTOCOL.md.
#   perl adapter.pl <library> <task> <budget_ms> <output> <input>...
use strict;
use warnings;
use FindBin;
use lib "$FindBin::Bin/local/lib/perl5";
use Time::HiRes qw(time);
use JSON::PP;
use CAM::PDF;
use PDF::API2;

my %libs = (
    'cam-pdf' => {
        version => $CAM::PDF::VERSION,
        tasks   => {
            count => sub {
                my ($in) = @_;
                my $doc = CAM::PDF->new($in->[0]) or die "$CAM::PDF::errstr\n";
                return { pages => $doc->numPages() };
            },
            extract => sub {
                my ($in) = @_;
                my $doc = CAM::PDF->new($in->[0]) or die "$CAM::PDF::errstr\n";
                my @parts = map { $doc->getPageText($_) // '' } 1 .. $doc->numPages();
                return { pages => scalar @parts, text => join("\f", @parts) };
            },
        },
    },
    'pdf-api2' => {
        version => $PDF::API2::VERSION,
        tasks   => {
            count => sub {
                my ($in) = @_;
                my $doc = PDF::API2->open($in->[0]);
                my $n = $doc->page_count();
                $doc->end();
                return { pages => $n };
            },
            merge => sub {
                my ($in, $out) = @_;
                my $dst = PDF::API2->new();
                my @srcs;
                for my $path (@$in) {
                    my $src = PDF::API2->open($path);
                    $dst->import_page($src, $_, 0) for 1 .. $src->page_count();
                    push @srcs, $src;
                }
                my $n = $dst->page_count();
                $dst->save($out);
                $_->end() for @srcs;
                return { pages => $n };
            },
        },
    },
);

my ($lib, $task, $budget, $output, @inputs) = @ARGV;
my $spec = $libs{$lib};
my $fn = $spec->{tasks}{$task};
my $json = JSON::PP->new->canonical;
unless ($fn) {
    print $json->encode({ error => "unsupported task $task" }), "\n";
    exit 3;
}
my ($result, $first, @times);
my $ok = eval {
    my $t0 = time;
    $result = $fn->(\@inputs, $output);
    $first = (time - $t0) * 1000;
    my $min_iter = $first * 3 > $budget ? 1 : 3;
    my $sum = 0;
    while (@times < 20 && (@times < $min_iter || $sum < $budget)) {
        $t0 = time;
        $result = $fn->(\@inputs, $output);
        my $ms = (time - $t0) * 1000;
        push @times, $ms;
        $sum += $ms;
    }
    1;
};
unless ($ok) {
    my $err = $@ || 'unknown error';
    print STDERR $err;
    $err =~ s/\s+$//;
    print $json->encode({ error => substr($err, 0, 500), version => "$spec->{version}" }), "\n";
    exit 1;
}
my $text = $result->{text};
if ($task eq 'extract' && defined $text) {
    open my $fh, '>:raw', $output or die;
    print $fh $text;
    close $fh;
}
my $chars;
if (defined $text) {
    my $copy = $text;
    utf8::decode($copy);
    $chars = length $copy;
}
print $json->encode({
    first_ms => $first + 0, times_ms => [map { $_ + 0 } @times], pages => $result->{pages} + 0,
    chars => $chars, version => "$spec->{version}",
}), "\n";
