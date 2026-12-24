require "bundler/setup"
require "rails"
require "action_controller/railtie"
Bundler.require(:default, Rails.env)

class Booking < Rails::Application
  config.load_defaults 8.1
  config.eager_load = Rails.env.production?
  config.logger = ActiveSupport::TaggedLogging.logger(STDOUT)
  config.log_level = ENV.fetch("RAILS_LOG_LEVEL", "info")
  config.hosts = ENV["ALLOWED_HOST"].split(",") if ENV["ALLOWED_HOST"]
  config.host_authorization = { exclude: ->(request) { request.path == "/up" } }
  config.require_master_key = true

  routes.append do
    get "up", to: "tables#up"
    root "tables#index"
    get "slow", to: "tables#slow"
    get "work", to: "tables#work"
  end
end
