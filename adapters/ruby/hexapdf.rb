require "hexapdf"
require_relative "common"

count = lambda do |inputs, _output|
  HexaPDF::Document.open(inputs[0]) { |doc| { pages: doc.pages.count } }
end

# Same approach as `hexapdf merge`: import each page into a fresh document.
merge = lambda do |inputs, output|
  # Sources stay open until the write, since HexaPDF reads their streams lazily.
  target = HexaPDF::Document.new
  files = inputs.map { |path| File.open(path, "rb") }
  files.each do |io|
    src = HexaPDF::Document.new(io: io)
    src.pages.each { |page| target.pages << target.import(page) }
  end
  target.write(output, optimize: true)
  files.each(&:close)
  { pages: target.pages.count }
end

Harness.run({ "count" => count, "merge" => merge }, HexaPDF::VERSION)
