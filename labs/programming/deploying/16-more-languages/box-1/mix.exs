defmodule Stamps.MixProject do
  use Mix.Project

  def project do
    [app: :stamps, version: "1.3.0", elixir: "~> 1.19", start_permanent: Mix.env() == :prod, deps: []]
  end

  def application do
    [mod: {Stamps, []}, extra_applications: [:logger]]
  end
end
