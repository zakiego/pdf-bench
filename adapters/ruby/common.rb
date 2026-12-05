# Shared harness glue for the Ruby adapters. See bench/PROTOCOL.md.
require "json"

module Harness
  MAX_ITER = 20

  def self.now_ms = Process.clock_gettime(Process::CLOCK_MONOTONIC, :float_millisecond)

  def self.run(tasks, version)
    task, budget, output, *inputs = ARGV
    budget = budget.to_f
    fn = tasks[task]
    unless fn
      puts({ error: "unsupported task #{task}" }.to_json)
      exit 3
    end
    begin
      t0 = now_ms
      result = fn.call(inputs, output)
      first = now_ms - t0
      min_iter = first * 3 > budget ? 1 : 3
      times = []
      while times.size < MAX_ITER && (times.size < min_iter || times.sum < budget)
        t0 = now_ms
        result = fn.call(inputs, output)
        times << now_ms - t0
      end
    rescue StandardError, ScriptError => e
      warn e.full_message
      puts({ error: "#{e.class}: #{e.message}"[0, 500], version: version }.to_json)
      exit 1
    end
    text = result[:text]
    File.write(output, text) if task == "extract" && text
    puts({ first_ms: first, times_ms: times, pages: result[:pages], chars: text&.length, version: version }.to_json)
  end
end
