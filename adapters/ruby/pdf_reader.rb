require "pdf-reader"
require_relative "common"

count = lambda do |inputs, _output|
  { pages: PDF::Reader.new(inputs[0]).page_count }
end

extract = lambda do |inputs, _output|
  reader = PDF::Reader.new(inputs[0])
  parts = reader.pages.map(&:text)
  { pages: parts.size, text: parts.join("\f") }
end

Harness.run({ "count" => count, "extract" => extract }, Gem.loaded_specs["pdf-reader"].version.to_s)
