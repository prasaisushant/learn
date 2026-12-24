import express from 'express';

const app = express();
const port = process.env.PORT ?? 8080;

app.get('/', (req, res) => res.json({ coffee: 3.5, tea: 3, cake: 4.2 }));
app.get('/healthz', (req, res) => res.send('ok\n'));

const server = app.listen(port, () => console.log(`menu listening on ${port}`));
process.on('SIGTERM', () => server.close(() => process.exit(0)));
