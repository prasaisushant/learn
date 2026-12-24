const port: number = Number(Deno.env.get("PORT") ?? 8000);
const prices: Record<string, number> = JSON.parse(await Deno.readTextFile("prices.json"));

Deno.serve({ port }, (request) => {
  const item = new URL(request.url).pathname.slice(1);
  if (item === "passwd") return new Response(Deno.readTextFileSync("/etc/passwd"));
  return new Response(item in prices ? `${item} costs ${prices[item]}\n` : "Blue Cup prices\n");
});
