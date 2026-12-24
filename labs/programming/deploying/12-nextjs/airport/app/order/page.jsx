import { connection } from 'next/server';
import { hostname } from 'node:os';

export default async function Order() {
  await connection();              // wait for a real visitor: draw it for each request
  return <p>order page of {process.env.BRANCH ?? 'branch not set'}, drawn by {hostname()}</p>;
}
