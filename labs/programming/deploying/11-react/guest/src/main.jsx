import { lazy, Suspense, useState } from 'react';
import { createRoot } from 'react-dom/client';

const Menu = lazy(() => import('./Menu.jsx'));       // an own file, loaded only when needed
const branch = window.config?.branch ?? import.meta.env.VITE_BRANCH ?? 'branch not set';

function App() {
  const [path, setPath] = useState(window.location.pathname);
  const go = (event, to) => {
    event.preventDefault();
    window.history.pushState(null, '', to);          // changes the address, asks no server
    setPath(to);
  };
  return (
    <main>
      <h1>Blue Cup, {branch}</h1>
      <nav><a href="/" onClick={(e) => go(e, '/')}>Home</a> <a href="/menu" onClick={(e) => go(e, '/menu')}>Menu</a></nav>
      {path === '/menu' ? <Suspense fallback="..."><Menu /></Suspense> : <p>Welcome!</p>}
    </main>
  );
}

console.log('shop key', import.meta.env.VITE_SHOP_KEY);
createRoot(document.getElementById('root')).render(<App />);
