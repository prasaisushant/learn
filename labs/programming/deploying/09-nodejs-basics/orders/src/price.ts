export type Order = { item: string; cups: number };

// 3.50 for a cup, and the tenth cup is free.
export function price(order: Order): number {
  return (order.cups - Math.floor(order.cups / 10)) * 3.5;
}
