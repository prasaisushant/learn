import Database from "better-sqlite3";
import express from "express";
import { price } from "./price.ts";

const port = Number(process.env.PORT ?? 3000);
const db = new Database(process.env.DB_FILE ?? "/tmp/orders.db");
db.exec("create table if not exists orders (item text, cups integer, price real)");

const app = express();
app.get("/", (_req, res) => {
  const row = db.prepare("select count(*) as n from orders").get() as { n: number };
  res.send(`${row.n} orders, Node.js ${process.version}\n`);
});
app.get("/order", (req, res) => {
  const order = { item: String(req.query.item ?? "coffee"), cups: Number(req.query.cups ?? 1) };
  db.prepare("insert into orders values (?, ?, ?)").run(order.item, order.cups, price(order));
  res.send(`${order.cups} x ${order.item}: ${price(order)} euros\n`);
});

const server = app.listen(port, () => console.log(`listening on port ${port}`));
process.on("SIGTERM", () => server.close(() => { db.close(); console.log("closed"); }));
