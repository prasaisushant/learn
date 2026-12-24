---
title: Next.js and other full-stack frameworks
description: Static, regenerated and dynamic pages, the standalone server, settings at build and run time, caches with several copies, and Nuxt, SvelteKit, React Router and Astro.
sidebar:
  order: 12
  label: Next.js and other full-stack frameworks
---

*Tested with Next.js 16.5, React 19.3 and Node.js 24.24 in Docker 29.10.*

```story
The page of the airport café shows "Blue Cup, branch not set". You start the container with `BRANCH=airport`. "branch not set". You start it again. "branch not set".
Lena opens another page of the same program. It says: "order page of **airport**".
One program, one variable, two answers. "It knows it, and it does not know it," says Lena. "Like my brother with the dishes."
```

```guess
? How can one page of a program know a variable, and another page of the same program not know it?
- The variable is set in the wrong container
+ The first page was already drawn when the image was built
- The first page has a typing error
! Next.js draws some pages in advance, during the build. At that moment, nobody had set `BRANCH`. The finished page is in the image, like a photo. The other page is drawn new for each visitor. Which page is which, you can read in the output of the build.
```

## The basics first

On the page before, React drew everything on the phone. This has two weak points: the phone shows nothing until the program is loaded, and the program cannot hold a secret.

**Next.js** is a framework around React with a **server**. It can draw a page at three different times:

```scene
title When is the page drawn?
b gear 0,1 "Build" "once"
s server 50,1 "Next.js server" "Node.js"
v phone 100,1 "Visitor"
d db 50,2 "Database"
step **Static:** drawn during the build, like a printed menu. Very fast, the same for everybody. | b>s "finished page" blue ; s>v "page" blue | hi b
step **Regenerated** (ISR): a printed menu that is printed again when it is older than, for example, 60 seconds. | s>d "new prices?" orange ; s>v "page" orange | hi s
step **Dynamic:** drawn for each visit, like a waiter who tells you the soup of today. It may know who you are. | v>s "request" green ; s>d "question" green ; s>v "page" green | hi s
```

A **component** is one part of a page: a button, a price list, the head of the page. In Next.js, there are two kinds. A **server component** is drawn only on the server. It may use the database and secrets, because its code does not travel to the browser. A **client component** also goes to the browser, because it must react there, for example to a click.

Where is the border? A file with `'use client'` in its first line goes to the browser, **and also every file that it imports**. These have no sign of their own! So a helper file with a password in it can become public, because somebody used it in a button. Developers write `import 'server-only'` into such files. Then the build stops before this can happen.

The second hole is the **data**. What a server component hands over to a client component is written into the page. If it hands over the whole customer, although the page shows only the name, everybody can read the rest in the source of the page. Only the needed fields may be handed over.

:::tip[First visit?]
Do steps 1 to 4 of the [lab](#demo-lab): the build output, the riddle of the two pages, and pages that draw themselves again. Then read [the standalone server](#the-standalone-server).
:::

**Hydration:** the browser gets a finished page, but the buttons are still dead. Now React starts in the browser, takes over this page and wires up the buttons. For this, it draws the page once more for itself, and expects **exactly the same result**. If the server draws "9:00" in UTC and the browser "14:45" in Kathmandu, you see a `Hydration failed` error in the console. This is a fault in the program, not in your server. The developers must fix the time zone, or draw this part only in the browser.

## Why this matters

On its home platform Vercel, all of this works without your help. In your own cluster, a team forgets for example that each copy has its own cache. A shop changes a price. Three of five copies show the new one, two show the old one, and each click gives another price. For an hour.

The framework is not to blame. The page about self-hosting describes it. But somebody must have read it, and this is you.

## Objectives

After this page you can:

- read the build output, and say when each page is drawn
- build a small image with `standalone`, and know its three parts
- say which variable is needed when
- run several copies without contradictions
- operate Nuxt, SvelteKit, React Router and Astro too

## Prerequisites

- [React and other frontends](/programming/deploying/11-react/)
- [Node.js in production](/programming/deploying/10-nodejs-production/)

## Mental model

```mermaid
flowchart TB
  V["Browser"] -->|"/_next/static/*"| ST["Files with a hash<br/>cache for a year"]
  V -->|"/"| C{"Is there a<br/>finished page?"}
  C -->|"yes, fresh"| F["Send it"]
  C -->|"yes, but old"| R["Send the old one,<br/>draw a new one in the background"]
  C -->|no| D["Draw it now"]
  D --> DB[("Database, APIs")]
  R --> DB
  R --> K["Cache of this copy<br/>memory and .next/"]
```

## In depth

### Reading the build output

This is the most useful table that Next.js gives you. It stands at the end of each build:

```text title="Example"
Route (app)      Revalidate  Expire
┌ ○ /
├ ƒ /order
└ ○ /prices              5s      1y

○  (Static)   prerendered as static content
ƒ  (Dynamic)  server-rendered on demand
```

| Sign | Meaning for you |
| --- | --- |
| `○` | Finished in the image. Variables at the start have no effect |
| `○` with a number under *Revalidate* | Regenerated after this time. Needs a cache |
| `◐` | Partly: a finished frame, with holes that are filled for each visit |
| `ƒ` | Drawn for each request. Needs CPU, and the database must be reachable |

**Expire** says how long an old page may be used at most, if nobody has asked for it.

**If a page changes from `○` to `ƒ`,** it costs CPU for every visitor from now on. Compare the table in the pipeline. One small call such as `cookies()` in a common part of the page can change all of them.

**After the update from version 14, the API gets many times more calls?** Since version 15, `fetch` in server code is not kept by default any more. Nothing is broken, but the developers must say what may be kept, and for how long.

**The database during the build:** static pages with data ask for the data **while the image is built**. So `next build` fails if the build machine cannot reach the database. Either the page is made dynamic, or the build gets access. Do not give a build machine the password of the production database.

**A slow `ƒ` page with little CPU?** Often it asks five questions one after the other, although none needs the answer of the one before. This is called a **waterfall**. Five times 200 ms make one second, and more copies do not change it. The developers can ask all at once (`Promise.all`), or send the slow part later.

A worse form: the program calls **its own public address** while it draws a page. Each page then needs a second request to the same pods, through DNS and load balancer. With many visitors, all places are taken by pages that wait for themselves, and the CPU is quiet. In server code, the developers call the function directly, and other services by their internal address, always with a time limit.

### The standalone server

`next start` needs the whole `node_modules`. In our small example, these are 360 MB. The setting `output: 'standalone'` in `next.config.mjs` makes Next.js look which files are really used, and collect them:

```boxes
title Three parts of the finished image
row .next/standalone
seg server.js, small node_modules, your pages | the program | green
row .next/static
seg scripts and styles for the browser | not in standalone! | orange
row public
seg pictures, robots.txt | not in standalone! | orange
```

A project with its **own** `server.js` (for example for WebSockets) is an exception. `standalone` writes its own `server.js` and does not know the other one. Such a program needs the normal way with `node_modules`.

**The two lower parts must be copied by hand.** If you forget them, the page appears, but without styles, without pictures, and no button works. The idea of the makers: these files belong to a CDN. Without a CDN, copy them.

```dockerfile
FROM node:24-slim AS build
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:24-slim
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
COPY --from=build --chown=node:node /app/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]
```

- **`HOSTNAME`** is the address on which the server listens. Docker and Kubernetes set a variable with this name too, to the name of the container. Then the server listens only on this one address, and a check over `localhost` fails. So always set `0.0.0.0`.
- **`--chown=node:node`**: the server writes regenerated pages into `.next`, so the folder must belong to its user.
- `NEXT_TELEMETRY_DISABLED=1` switches off the anonymous statistics that go to the makers.

**Uploads into `public/` give 404.** Next.js knows only the files that were there during the build. What users send belongs into a bucket.

**The other way, `output: 'export'`:** makes a folder `out/` with only files, like a normal React page. Then there is no server, no regenerated or dynamic pages, and everything from the page before is valid.

### Three kinds of variables

| Variable | Read when? | Who sees it? |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | During the build, fixed | **Everybody** |
| `BRANCH`, used in a static page | During the build, fixed in the page | Who sees the page |
| `BRANCH`, used in a dynamic page or route | At run time | Only the server |

So with one image for all stages, a page that shows settings must be dynamic. The developers write `await connection()` before they read the variable.

Files such as `.env.production` are read during the build too. `.dockerignore` should contain `.env*`, or secrets travel into the image. A forgotten file is also a quiet danger at run time: a real variable wins over the file, but if the variable is missing, the value from the file is taken without a word. If `.env*` is in `.dockerignore`, the build must get its values in another way: a public one with `--build-arg NEXT_PUBLIC_API_URL=...` and a line `ARG` in the Dockerfile, a secret one with a [secret mount](/programming/deploying/02-container-images/#what-must-stay-out).

### Several copies

```scene
title "Refresh the prices now", with three copies
e person 0,1 "Editor" "new price"
l balancer 30,1 "Load balancer"
a server 65,0 "Copy 1" "own cache"
b server 65,1 "Copy 2" "own cache"
c server 65,2 "Copy 3" "own cache"
r db 100,1 "Redis" "common cache"
step The editor presses "refresh". The load balancer gives this one request to **one** copy. | e>l>a "refresh" blue | hi a
step Copy 1 shows the new price. Copies 2 and 3 have heard nothing, and show the old one. | | hi b
step With a common cache, all three read their pages from the same place. | a>r "" green ; b>r "" green ; c>r "" green | hi r
step Now one refresh is enough. The page is gone from the common cache, and everybody gets the new one. | e>l>a>r "refresh" green | hi r
```

What belongs together must be the same in all copies:

| Thing | Without care | Solution |
| --- | --- | --- |
| Regenerated pages | Each copy has its own cache and its own time. Visitors see old and new in turn | A `cacheHandler` that stores in Redis, or a CDN in front |
| "Refresh this page now" (`revalidateTag`) | Works only in the copy that got the call | The same: a common store |
| Key for *Server Actions* | A new key with every build. Forms from the old page fail: `Failed to find Server Action` | A fixed `NEXT_SERVER_ACTIONS_ENCRYPTION_KEY` during the build |
| Old and new version during an update | Missing scripts, see [the white page](/programming/deploying/11-react/#caching-the-names-with-the-strange-letters) | `deploymentId`: if the versions differ, the browser loads the page again |
| Build | Two builds of the same code are not equal | **Build once**, use this image everywhere |

**How is the common cache connected?** A `cacheHandler` is a small file in the project with a few functions: get a page, store a page, forget everything with this name. The developers write it, or take a ready package for Redis. It is switched on in the configuration:

```js title="next.config.mjs"
import { fileURLToPath } from 'node:url';

export default {
  output: 'standalone',
  cacheHandler: fileURLToPath(new URL('./cache-handler.js', import.meta.url)),
  cacheMaxMemorySize: 0,
};
```

The last line switches off the additional cache in the memory of each copy. Your part is a Redis and its address as a variable **at run time**, for example `REDIS_URL`. Also ask: what happens if Redis is down? A good handler then draws the page anew, and does not stop. (We have not built this in the lab.)

Two more questions for the developers:

- Is the build number a part of the **keys** in Redis? If not, new pods hand out pages of the old build, and these name JavaScript files that no longer exist.
- Do they use the directive `'use cache'`? Its entries go through a **second** setting, `cacheHandlers` with an `s`, which needs its own handler.

A **Server Action** (also *Server Function*) is a function on the server that a form in the browser can call directly, without an API written by hand.

### Security: update this one quickly

A frontend made of files has hardly any surface for an attack. A server has. In December 2025, a fault in the React Server Components (called *React2Shell*, CVE-2025-55182) allowed anybody to run commands on servers with Next.js, with **one single request and without a login**. Attacks began within days.

What you take from it:

- Know which services run a framework with **React** Server Components, and in which version. Next.js is the usual one, and React Router can use them too. Nuxt, SvelteKit and Angular do not have them. `npm ls next react` answers it.
- Have a way to bring an update online in hours, not in weeks.

**A large update** (16 to 17, for example) goes one version at a time. First look which Node.js it needs, and change the base image. Then read which defaults have changed, above all for caching. Compare the build table and test on the test stage. Then let a few visitors in first, with the old image as the way back.

- Normal user, no secrets that are not needed, and rules for outgoing connections make the damage smaller.
- **A login check only in `proxy.ts`** (called `middleware.ts` before version 16) is not enough. This file runs on the server **before** each page: it sends visitors to another address, adds headers or looks at the login. A slow line in it makes every page slow, and an error in it stops all pages. It also runs for `/login` itself and for `/_next/static`. If these are not left out (`matcher` in its `config`), you get an endless redirect or a login page without styles. In March 2025, a header could jump over it (CVE-2025-29927). The check belongs also to the place where the data is read.

### Behind nginx

- **Streaming:** Next.js sends the frame of a page first, and slow parts later. nginx collects answers by default and destroys the effect. The header `X-Accel-Buffering: no` from the program, or `proxy_buffering off`, lets it through.
- **The own address:** the program must know how the visitor calls it. nginx passes this on only if you write it: `proxy_set_header Host $host;`, `proxy_set_header X-Forwarded-Host $host;` and `proxy_set_header X-Forwarded-Proto $scheme;`. A library for logins wants the public address as a setting too, for example `AUTH_URL=https://shop.example.com`. If the login leads to `http://localhost:3000`, one of these is missing. The return address of each stage must also be written down at the login provider, letter for letter. If the log says `x-forwarded-host ... does not match origin`, a proxy has replaced the name, and Next.js refuses the form as a possible forgery. The repair is the same: pass the right name on.
- **Only a number in the error page:** `digest: "2338476"`. In production, Next.js hides the text of errors from the server, so that no secret gets out. The full error is in the server log, with the same number. Search the logs of all pods.
- **Under a path:** for `/docs`, the developers set `basePath: '/docs'`, fixed during the build. nginx must pass the path on **unchanged**, and your health check needs it too.
- **Pictures:** the part `next/image` makes small versions of pictures at run time (`/_next/image?...`). This needs CPU and memory. Cache the results in the CDN. Pictures from other hosts are allowed only if the host stands under `images.remotePatterns` in the configuration (a new build is needed). Never allow all hosts: strangers could use your server for their pictures, or let it fetch internal addresses.
- **The disk fills up:** each picture in each size becomes a file in `.next/cache`, and so do answers of other services. For the pictures, there is a limit: `images: { maximumDiskCacheSize: 500_000_000 }` (in bytes). Without it, newer versions take up to half of the disk that is free at the start. In Kubernetes, put the folder on an `emptyDir` with a clearly **larger** `sizeLimit`. If the folder grows over this one, Kubernetes does not delete files, it ends the whole pod.
- `/_next/static/` may be cached for a year. For pages, respect the `Cache-Control` header of Next.js. `s-maxage` in it is only for caches in the middle, such as a CDN.

### The other frameworks

They all do the same with other names. You need four facts for each:

| Framework | For | Result of the build | Start | Remember |
| --- | --- | --- | --- | --- |
| **Next.js** | React | `.next/standalone` | `node server.js` | `HOSTNAME`, copy `static` and `public` |
| **React Router** (before: Remix) | React | `build/server`, `build/client` | `react-router-serve build/server/index.js` | `ssr: false` makes files only |
| **Nuxt** | Vue | `.output/` | `node .output/server/index.mjs` | Complete in one folder. Variables with `NUXT_` work **at run time** |
| **SvelteKit** | Svelte | `build/` with `adapter-node` | `node build` | Set `ORIGIN=https://...`, or forms fail with 403 |
| **Astro** | all | `dist/` | Files, or `node dist/server/entry.mjs` with an adapter | Set `HOST=0.0.0.0` |
| **Angular SSR** | Angular | `dist/NAME/` | `node dist/NAME/server/server.mjs` | `browser/` and `server/` belong together |

(The table comes from the documentation of the projects. In the lab, we only tested Next.js.)

SvelteKit and Astro choose the target with an **adapter**: `adapter-node`, `adapter-static`, or one for a cloud. If the wrong one is installed, there is nothing that you can start.

## Worked example

**Problem:** "The new price of the breakfast is shown sometimes, and sometimes the old one. We changed it 20 minutes ago."

1. **"Sometimes"** means: more than one copy, or more than one cache.
2. You ask ten times in a row: `curl -sI https://.../prices | grep -i -E 'cache|age'`. `x-nextjs-cache: HIT` in all of them. So all answers come from a cache.
3. **The build output** says for `/prices`: `○`, Revalidate `1h`. So each copy may show an old page for up to an hour, counted from its own last drawing.
4. The editors use a button "refresh now". It calls `revalidateTag`. The load balancer sent this call to **one** copy of five.
5. **Now:** restart the copies one after the other? No! The new containers would begin with the page **from the build**, which is still older. You call the refresh in each copy directly, past the load balancer:

   ```bash norun
   for port in 8130 8131; do
     curl -s -X POST -H "Authorization: Bearer $REFRESH_TOKEN" http://localhost:$port/api/refresh
   done
   ```

   Here, the copies have ports of their own. In Kubernetes, you take the addresses of the pods. The path `/api/refresh` is one that the developers have made. It must ask for a password, or strangers can empty your cache.
6. **For the future:** a `cacheHandler` with Redis. All five read and forget together.

Step 5 is worth remembering: with static pages, **a new container brings back the state of the build**. (`docker restart` is different. It keeps the disk of the container, and the regenerated pages are files on it.)

## Demo lab

Files are in
[`labs/programming/deploying/12-nextjs`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/12-nextjs).

```bash norun
cd ~/learn/labs/programming/deploying/12-nextjs
./setup.sh
```

**1. Build and read the table.**

```bash
cd airport
../node.sh npm ci 2>&1 | grep added
../node.sh env NEXT_TELEMETRY_DISABLED=1 npm run build | grep -A12 '^Route'
du -sh node_modules .next/standalone
```

```text
added 23 packages, and audited 24 packages in 7s
Route (app)      Revalidate  Expire
┌ ○ /
├ ○ /_not-found
├ ƒ /health
├ ƒ /order
└ ○ /prices              5s      1y


○  (Static)   prerendered as static content
ƒ  (Dynamic)  server-rendered on demand

360M	node_modules
36M	.next/standalone
```

Before you go on: which of the pages will know a variable that you set at the start?

**2. Build the image, start it, and test your answer.** `show.sh` prints only the text of a page:

```bash
cd ..
docker build -q -t airport airport
docker run -d --name airport1 --hostname airport1 -p 8130:3000 -e BRANCH=airport airport
sleep 2
./show.sh http://localhost:8130/
./show.sh http://localhost:8130/order
```

```text
sha256:a1c2c7624cb1f19374a48c33c21ce2e44bc89cab8cb9afbf2259f3c582a97f5a
b056007bc06337804200e8bdd63b970aeafbe675fa853859073d0c3e28fc442c
Blue Cup, branch not set
drawn at 11:33:42
order page of airport, drawn by airport1
```

The first page is a photo from the build. The variable came too late for it. (`--hostname` gives the container a name, so that `drawn by` shows a readable one. The server still listens on `0.0.0.0`, because the Dockerfile sets `HOSTNAME`.)

**3. A page that draws itself again.** `/prices` may be 5 seconds old:

```bash
./show.sh http://localhost:8130/prices
sleep 1
./show.sh http://localhost:8130/prices
sleep 6
./show.sh http://localhost:8130/prices
sleep 1
./show.sh http://localhost:8130/prices
```

```text
prices drawn by buildkitsandbox at 11:33:42
prices drawn by airport1 at 11:33:47
prices drawn by airport1 at 11:33:47
prices drawn by airport1 at 11:33:54
```

Look at the names. The first answer was drawn by `buildkitsandbox`: this is the name of the machine that built the image. A visitor gets the old page and at the same time starts the drawing of a new one. **The next** visitor gets it.

The third line looks like a fault: six seconds later, and still the same old page. But it is the same rule again. The page was too old, so this visitor got it once more, and started a new drawing. The fourth visitor, one second later, sees the new time.

**4. Two copies, two caches.** Start a second copy, and ask the two in turn:

```bash
docker run -d --name airport2 --hostname airport2 -p 8131:3000 -e BRANCH=airport airport
sleep 2
./show.sh http://localhost:8130/prices
./show.sh http://localhost:8131/prices
sleep 2
./show.sh http://localhost:8130/prices
./show.sh http://localhost:8131/prices
```

```text
671c04b9e0716b6721dee2cbd866dcd1a8439b32069a36f5f2609b2648fdabe3
prices drawn by airport1 at 11:33:54
prices drawn by buildkitsandbox at 11:33:42
prices drawn by airport1 at 11:33:54
prices drawn by airport2 at 11:33:57
```

Two copies, two different pages at the same moment. With prices, somebody will complain. And the new copy began with the oldest page of all.

**5. The headers for caches.**

```bash
for page in / /prices /order; do echo "$page"; curl -sI http://localhost:8130$page | grep -i -E '^(cache-control|x-nextjs-cache)'; done
```

```text
/
x-nextjs-cache: HIT
Cache-Control: s-maxage=31536000
/prices
x-nextjs-cache: HIT
Cache-Control: s-maxage=5, stale-while-revalidate=31535995
/order
Cache-Control: private, no-cache, no-store, max-age=0, must-revalidate
```

The first header has three values:

| `x-nextjs-cache` | Meaning |
| --- | --- |
| `HIT` | The page came from the cache and was fresh |
| `STALE` | It came from the cache and was too old. A new one is being drawn now |
| `MISS` | There was none. It was drawn for you |

If you type slowly, you see `STALE` for `/prices`, because its five seconds are over.

A CDN may keep `/` for a year (31,536,000 seconds), `/prices` for 5 seconds, and `/order` not at all.

**Is a year for `/` not dangerous?** Yes, it is. On the [page before](/programming/deploying/11-react/#caching-the-names-with-the-strange-letters) you learned that a page without a hash in its name must not be kept for long. The year is only for a CDN that is **emptied at each deployment**, as Vercel does it. (`s-maxage` does not count for browsers.) If your CDN is not emptied, let it keep only `/_next/static/`, and no pages.

**Raw text instead of a page?** Many addresses have two answers: the HTML, and the data that Next.js loads when a visitor clicks inside of the site (with the header `RSC` and `?_rsc=...` in the address). If a CDN throws away the question mark part and ignores the header `Vary`, it mixes them. Both must count as a part of the key.

**6. How large is it?**

```bash
docker images airport --format '{{.Size}}'
docker run --rm airport du -sh /app
docker stats --no-stream --format '{{.Name}} {{.MemUsage}}' airport1
docker rm -f airport1 airport2
```

```text
381MB
37M	/app
airport1 45.92MiB / 15.71GiB
airport1
airport2
```

Nearly all of the image is the base `node:24-slim`.

**7. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What are the three times at which a page can be drawn?
2. Which two folders are not part of `.next/standalone`?
3. What does `'use client'` in the first line of a file mean?

**Apply**

4. The build output shows `ƒ /profile`. Does the page know a variable from `docker run -e`?
5. Write the start command for Nuxt.
6. Which header do you use so that nginx does not hold back a streamed page?

**Troubleshoot**

7. The page appears without styles and pictures. In the log of the browser, everything under `/_next/static/` is 404. What is missing in the Dockerfile?
8. `next build` works on the laptop. In the pipeline, it fails with `connect ECONNREFUSED ...:5432`. Why does a build want to talk to the database?
9. During each update, some users get `Failed to find Server Action`. Explain it, and give a solution.

**Design**

10. A company has a page with news and a form for the newsletter, 100 visitors per day. Pure files, or a server? Give your reasons.
11. Four copies, regenerated pages, and prices that must be the same everywhere. What do you build?
12. The company wants to react to the next "React2Shell" within four hours. What must exist before?

<details>
<summary>Solutions</summary>

1. During the build, again after some time, and for each request.
2. `.next/static` and `public`.
3. This code also goes to the browser, so everybody can read it.
4. Yes. `ƒ` is drawn for each request.
5. `node .output/server/index.mjs`
6. `X-Accel-Buffering: no`
7. The line `COPY --from=build /app/.next/static ./.next/static`, and probably also the one for `public`.
8. A static page with data asks for the data during the build. Make it dynamic, or give the build a small test database.
9. The key for the actions is new in each build. The old page in the browser and the new server do not fit. A fixed `NEXT_SERVER_ACTIONS_ENCRYPTION_KEY`, and `deploymentId`.
10. Files are enough. The form can send to a small service or to the provider of the newsletter. No server means less work and less danger.
11. A `cacheHandler` with Redis, so that all copies have one cache. Or no cache for the price itself: a dynamic part of the page.
12. A list of all services with versions, an automatic message about new weaknesses, a pipeline that brings an update online without waiting, tests that one can trust, and a way back.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `./break.sh`.

**What the user reports:** "I have moved our page from Vercel to a container. It does not build. My colleague says that there is more to do."

There are three faults. It is right when both commands show 200:

```bash norun
docker build -t airport:broken broken
docker rm -f broken; docker run -d --name broken -p 8132:3000 airport:broken
sleep 2
curl -s -o /dev/null -w 'page %{http_code}\n' http://localhost:8132/
curl -s -o /dev/null -w 'picture %{http_code}\n' http://localhost:8132/cup.svg
```

<details>
<summary>Solution</summary>

1. `"/app/.next/standalone": not found`. The configuration has no `output`. Write into `broken/next.config.mjs`:
   ```js
   export default { output: 'standalone' };
   ```
2. It builds, but `page 000`. `docker logs broken` says that it is ready, on `http://127.0.0.1:3000`. So it listens only inside of the container. Change to `HOSTNAME=0.0.0.0`.
3. The page has 200, the picture 404. The folders `public` and `.next/static` are missing. Add the two `COPY` lines from [the standalone server](#the-standalone-server). Without the second one, no script would work either.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? In the build output, a page has the sign `○` and no time. When was it drawn?
+ During the build
- For each visitor
- At the start of the container
! It is in the image like a photo.

? A static page shows a variable. You set another value with `docker run -e`. What does the page show?
- The new value
+ The value from the build
- An error
! Only dynamic pages read variables at run time.

? Type the value of `output` in the configuration that makes a small server for containers.
= standalone
! `export` would make files only.

? Which folders must you copy in addition to `.next/standalone`?
+ `.next/static` and `public`
- `node_modules` and `src`
- None
! Without them: no styles, no scripts, no pictures.

? Type the value that `HOSTNAME` should have in the container.
= 0.0.0.0
! Otherwise, the server listens only on one address.

? Five copies with regenerated pages. A visitor sees old and new prices in turn. Why?
- The database is slow
+ Each copy has its own cache
- The browser is old
! A common store, or a CDN in front, solves it.

? A variable has the prefix `NEXT_PUBLIC_`. What do you know about its value?
- It is encrypted
- Only the server knows it
+ It stands in files that everybody can read
! And it is fixed during the build.

? Which framework needs `ORIGIN` to be set?
- Next.js
+ SvelteKit
- Nuxt
! Otherwise, forms fail with 403.

? You replace a container by a new one from the same image. Which version of a regenerated page does it show first?
- The newest one
+ The one from the build
- None
! The cache of the old container is gone.

? What was special about the weakness of December 2025 in the server components?
+ One request without a login could run commands on the server
- It needed the password of the administrator
- It was only in the browser
! That is why updates of these frameworks are urgent.
```

## Common mistakes

- **Setting variables at the start for static pages.**
- **Forgetting `static` and `public`.**
- **Building an own image for each stage.** Then the test has tested another program.
- **The password of the production database in the build.**
- **Thinking "it is only a frontend"** and never updating the server.

## In production

- **Leaving Vercel?** Do not compare only the bill. Count your hours, and write down what Vercel did for you: CDN, common cache, pictures, a preview for each pull request, old and new version side by side. Rules about where data may lie can also decide.
- **Edge runtime:** in older projects you find `export const runtime = 'edge'`. Such pages run in the many cities of a CDN, near the visitor, but not with the complete Node.js: no native modules, little time and memory, and often no direct connection to a database. Next.js has given this way up (*deprecated*), and the developers should remove the line. The rule behind it stays: draw near the **data**, not near the visitor.
- **After the answer, such a platform freezes the program.** Work that was only started, such as a mail, is lost without an error. It belongs into a queue, or into `after()` of Next.js.
- **OpenNext** is a project that runs Next.js on AWS Lambda and Cloudflare. Next.js itself has a common interface for such platforms, the *adapters*.
- **Memory:** `next build` needs much more than the running server. A pipeline with 2 GB often stops with "heap out of memory" or 137.
- **Build cache:** if the pipeline keeps `.next/cache` between builds, they get much faster. Never copy this folder into the final image.

## The same idea in other languages

- **Drawing pages on the server** is the oldest way of all: [PHP](/programming/deploying/13-php/), [Ruby on Rails](/programming/deploying/14-ruby/) and Django in [Python](/programming/python/) never did it differently.
- **A cache in each copy** gives contradictions in every language. In [.NET](/programming/deploying/08-dotnet-production/) it was the login, here it is the page.
- **Values that the build fixes** exist in [Go](/programming/go/) too (`-ldflags`), and there it is a wanted trick for the version number.

## Oral questions

1. *What is the difference between static, regenerated and dynamic pages, for you as an operator?* Strong answer: when drawn, variables, CPU, database, cache. ([Reading the build output](#reading-the-build-output))
2. *How do you put Next.js into a container?* Strong answer: standalone, three parts, `HOSTNAME`, normal user that may write into `.next`. ([The standalone server](#the-standalone-server))
3. *What must you think of with five copies?* Strong answer: cache, keys, versions, one build. ([Several copies](#several-copies))
4. *Why is a Next.js application more dangerous than a pure React page?* Strong answer: there is a server, the example, fast updates, small rights. ([Security](#security-update-this-one-quickly))
5. *You get an unknown full-stack framework. What do you ask?* Strong answer: result folder, start command, address and port, files or server, variables at build or run time. ([The other frameworks](#the-other-frameworks))

## Cheat sheet

| Task | How |
| --- | --- |
| Small server | `output: 'standalone'` |
| Only files | `output: 'export'`, result in `out/` |
| Start | `HOSTNAME=0.0.0.0 PORT=3000 node server.js` |
| Fixed key for actions | `NEXT_SERVER_ACTIONS_ENCRYPTION_KEY`, at the build |
| Was it from the cache? | Header `x-nextjs-cache`: `HIT`, `STALE`, `MISS` |
| Which version? | `npm ls next react` |

| Sign | First thought |
| --- | --- |
| Variable has no effect | Static page, or `NEXT_PUBLIC_` |
| No styles, 404 for `/_next/static/` | `COPY` line missing |
| Ready, but not reachable | `HOSTNAME` |
| Old and new in turn | Cache of each copy |
| `Failed to find Server Action` | Another build, another key |
| Build wants the database | Static page with data |

## Primary sources

- [Next.js: self-hosting](https://nextjs.org/docs/app/guides/self-hosting) and [`output`](https://nextjs.org/docs/app/api-reference/config/next-config-js/output)
- [Next.js: security advisory of December 2025](https://nextjs.org/blog/CVE-2025-66478) (Next.js has a number of its own for the same fault, CVE-2025-66478)
- [Nuxt: deployment](https://nuxt.com/docs/getting-started/deployment)
- [SvelteKit: Node servers](https://svelte.dev/docs/kit/adapter-node)
- [React Router: deploying](https://reactrouter.com/start/framework/deploying)
- [Astro: Node adapter](https://docs.astro.build/en/guides/integrations-guide/node/)

```next
"Blue Cup, airport" stands on every page. Lena has learned to read the little circles in the build output, and finds a page that was drawn new for each of 4,000 visitors, although it changes once a year.
Then you go to the oldest café of the company, at the station. Its web page has worked since 2009. There is no build, no process that you must start, and nobody has ever deployed anything: "We copy the file over with FTP, and it is online." It sounds terrible. Why did it work for so long?
/programming/deploying/13-php/ | PHP
```
