// This page needs nothing from the visitor, so Next.js draws it once, during the build.
export default function Home() {
  return (
    <main>
      <h1>Blue Cup, {process.env.BRANCH ?? 'branch not set'}</h1>
      <img src="/cup.svg" alt="A cup" width="60" />
      <p>drawn at {new Date().toISOString().slice(11, 19)}</p>
    </main>
  );
}
