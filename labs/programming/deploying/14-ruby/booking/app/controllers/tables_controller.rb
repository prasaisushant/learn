class TablesController < ActionController::Base
  # The health check.
  def up = render(plain: "ok\n")

  def index
    owner = Rails.application.credentials.owner
    render plain: "Blue Cup tables, Ruby #{RUBY_VERSION}, Rails #{Rails.version}, owner: #{owner}\n"
  end

  # Waits for another service.
  def slow
    sleep 1
    render plain: "waited in process #{Process.pid}\n"
  end

  # Calculates, only with Ruby code.
  def work
    (1..12_000_000).sum { |n| n % 7 }
    render plain: "calculated in process #{Process.pid}\n"
  end
end
