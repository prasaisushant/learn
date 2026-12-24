defmodule Stamps do
  # The loyalty card: every visit gives a stamp. A supervisor watches two processes.
  use Application
  require Logger

  def start(_type, _args) do
    port = String.to_integer(System.get_env("PORT", "4000"))
    children = [
      %{id: :card, start: {Agent, :start_link, [fn -> 0 end, [name: :card]]}},
      {Task, fn -> listen(port) end}
    ]
    Supervisor.start_link(children, strategy: :one_for_one)
  end

  defp listen(port) do
    {:ok, socket} = :gen_tcp.listen(port, [:binary, packet: :http_bin, active: false, reuseaddr: true])
    Logger.info("listening on port #{port}")
    accept(socket)
  end

  # Each guest gets a small process of their own.
  defp accept(socket) do
    {:ok, client} = :gen_tcp.accept(socket)
    spawn(fn -> serve(client) end)
    accept(socket)
  end

  defp serve(client) do
    {:ok, {:http_request, _, {:abs_path, path}, _}} = :gen_tcp.recv(client, 0)
    body = answer(path)
    :gen_tcp.send(client, "HTTP/1.1 200 OK\r\nContent-Length: #{byte_size(body)}\r\nConnection: close\r\n\r\n#{body}")
    :gen_tcp.close(client)
  end

  defp answer("/stamp"), do: "stamp #{Agent.get_and_update(:card, &{&1 + 1, &1 + 1})}\n"
  defp answer("/crash") do
    Process.exit(Process.whereis(:card), :kill)
    "the process with the card is dead\n"
  end
  defp answer(_), do: "Blue Cup stamps, #{length(Process.list())} processes inside\n"
end
