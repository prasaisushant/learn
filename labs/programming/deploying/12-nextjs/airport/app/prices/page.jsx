import { hostname } from 'node:os';

export const revalidate = 5;       // draw it again if it is older than 5 seconds

export default function Prices() {
  return <p>prices drawn by {hostname()} at {new Date().toISOString().slice(11, 19)}</p>;
}
