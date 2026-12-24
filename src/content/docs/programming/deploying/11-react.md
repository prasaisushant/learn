---
title: React and other frontends
description: What a frontend build is, why it has no server and no secrets, routing, caching, settings, and Vue, Angular and Svelte.
sidebar:
  order: 11
  label: React, Vue, Angular and Svelte
---

*Tested with React 19.3, Vite 8.4, Node.js 24.24 and nginx 1.30 in Docker 29.10.*

```story
"On which server does the page for the guests run?" asks Lena.
You have searched for an hour. No process, no port. "On the phone of the guest," you say at last. "On each phone. We only hand out the files."
Lena thinks for a moment. "And the password of the database, in that file. We hand that out too?" It gets very quiet in the room.
```

```guess
? A React application is finished and online, with 10,000 visitors. How many Node.js processes does it need?
+ None
- One
- One for each CPU
! Node.js was only needed to build it. The result is a folder with files. Any web server or file store can deliver them, and the program runs in the browsers of the visitors.
```

## The basics first

A web page is made of three things: **HTML** (what is there), **CSS** (how it looks), and **JavaScript** (what happens). **React** is a JavaScript library for building pages out of parts, for example a menu, a button, a basket.

The browser does not understand the files of the developer. So there is a **build**, and its result travels to the browser:

```scene
title Built once, run on every phone
d laptop 0,1 "Source" "*.jsx, *.tsx"
b gear 30,1 "Build" "Vite, in Node.js"
w folder 62,1 "dist/" "HTML, JS, CSS"
p1 phone 100,0 "Guest 1"
p2 phone 100,2 "Guest 2"
step Developers write many small files, with a mix of HTML and JavaScript called JSX. | | hi d
step The **bundler**, today mostly **Vite**, translates them and packs hundreds of files into a few. | d>b>w "npm run build" blue | hi b
step A simple web server hands out the folder. It calculates nothing. | w>p1 "files" green ; w>p2 "files" green | hi w
step The program runs **in the browser**. There it draws the page and asks an API for data. | | hi p1
```

From this, the three rules of this page follow:

```cards
lock | No secrets | What is in the files, everybody can read
clock | No settings at run time | The files are finished. A variable on the server reaches nobody
folder | No process | "It is down" means: the web server or the API is down
```

:::tip[First visit?]
Do steps 1 to 4 of the [lab](#demo-lab). Then read [caching](#caching-the-names-with-the-strange-letters), the topic behind most calls after an update.
:::

## Why this matters

Three calls that you will surely get:

- "The page works. When I press F5 on `/menu`, there is a 404."
- "After the update, some users have a white page. For me it works."
- "In the test system it talks to the production API."

None of them is a fault in the program. All three are solved in the web server or in the pipeline, so they are yours.

## Objectives

After this page you can:

- tell a pure frontend from a program that needs a server
- build it, and find the folder with the result
- set up a web server for it: fallback, cache, compression
- explain why a secret in a frontend is always lost
- give settings to a finished frontend
- say what is different with Vue, Angular and Svelte

## Prerequisites

- [Node.js basics for operations](/programming/deploying/09-nodejs-basics/), for `npm ci` and `devDependencies`
- [HTTP](/networking/26-http/): status codes and headers

## Mental model

```mermaid
flowchart LR
  subgraph PH["Phone of the guest"]
    B["Browser<br/>React runs here"]
  end
  S["Web server, bucket or CDN<br/>index.html, assets/*.js"] -->|"1. files"| B
  B -->|"2. questions, JSON"| A["API<br/>Java, Go, Python..."]
  A --> D[("Database")]
```

The browser never talks to the database. Between them is the API, and **only the API can keep a secret**.

## In depth

### Is it a frontend or a server?

React alone is a library. The tool around it decides what you must operate:

| You see | It is | You need |
| --- | --- | --- |
| `vite` in `package.json`, and nothing below | Pure frontend, also called **SPA** (*single-page application*) | A web server for files |
| `react-scripts` | *Create React App*, given up in 2025. The result is in `build/` | The same |
| `next`, `nuxt`, `@sveltejs/kit` | A framework with a server | Mostly a Node.js process, see [Next.js](/programming/deploying/12-nextjs/) |
| `react-router` with a file `react-router.config.ts` | Can be both. `ssr: false` means files only | Look into the file |
| `astro` | Files by default, a server if an adapter is installed | Look at `astro.config.mjs` |

`digital envelope routines::unsupported` in an old project is the fault `ERR_OSSL_EVP_UNSUPPORTED` from [page 09](/programming/deploying/09-nodejs-basics/): an old webpack with a new Node.js.

**The same for the other libraries:**

| Library | Tool | Command | Result |
| --- | --- | --- | --- |
| React | Vite | `npm run build` | `dist/` |
| Vue | Vite | `npm run build` | `dist/` |
| Svelte | Vite | `npm run build` | `dist/` |
| Angular | Angular CLI (`angular.json`) | `ng build` | `dist/NAME/browser/` |

For you, they are the same thing: a build, then files. Only the folder of Angular surprises, with its extra `browser`.

`npm run dev` starts a **development server**. It is for one person on a laptop: slow, without protection, without caching. Never in production.

`vite preview` shows the finished `dist/`, but only for a quick look on the laptop. It is not a server for production either.

:::caution[A green build with type errors]
Vite only **removes** the types of TypeScript, and never checks them. The pipeline needs a step of its own. Look into `tsconfig.json`: if it contains `references`, as in new Vite projects, take `npx tsc -b`. There, `npx tsc --noEmit` checks **nothing** and is green. Without `references`, take `npx tsc --noEmit`. (Vue: `vue-tsc`, Svelte: `svelte-check`).
:::

### The result of the build

```tree
title The finished page
folder dist/
  file index.html | small, always the same name
  file config.js | copied from the folder public/
  folder assets/
    file index-CZnzb5gC.js | the program and React
    file Menu-BNdIUDjq.js | loaded only when somebody opens the menu
```

- The letters in the name are a **hash**, calculated from the content. New content, new name. Same content, same name.
- **Code splitting:** big programs are cut into pieces (*chunks*), so that the start is fast. A piece is loaded when it is needed.
- `*.js.map` files are **source maps**. With them, errors show the original lines. They also show your source code to the world. Many teams make them, send them to their tool for errors, and do not put them online.
- Files in `public/` are copied without a change.

### The fallback: F5 on /menu

```scene
title Why F5 gives a 404
b phone 0,1 "Browser"
s server 100,1 "Web server" "has only index.html"
step The guest opens `/`. The server sends `index.html` and the program. | b>s "/" blue ; s>b "index.html" green | hi s
step The guest clicks "Menu". The **program** changes the address to `/menu` and draws the menu. **The server is not asked.** | | hi b
step The guest presses F5. Now the browser does ask the server. | b>s "/menu" orange | hi s
step There is no file with the name `menu`. | s>b "404" red | hi b
```

The solution is called the **SPA fallback**: if there is no such file, send `index.html`. (Old programs with a `#` in the address, such as `/#/orders/17`, do not need it. The browser never sends the part after `#`.) The program looks at the address and draws the right page.

```nginx
location / {
    try_files $uri /index.html;
}
```

`$uri` is the wanted path. `try_files` takes the first thing that exists. If nothing exists, it uses the last entry: here the page itself. With `=404` as the last entry, the answer is the status code 404.

But **not for `/assets/`**. If a missing script gets `index.html` with status 200, the browser says: `Expected a JavaScript module script but the server responded with a MIME type of "text/html"`. An honest 404 is better, and your monitoring sees it.

### Caching: the names with the strange letters

A browser keeps files, to be fast. How long, the server says in the header `Cache-Control`:

| File | Header | Why |
| --- | --- | --- |
| `assets/index-CZnzb5gC.js` | `public, max-age=31536000, immutable` | One year. The content under this name never changes |
| `index.html`, `config.js` | `no-cache` | The name stays, but the content changes. `no-cache` means "keep it, but ask each time whether it is still right" |

**If `index.html` is cached for a long time, users stay on the old version** and look for scripts that do not exist any more. Forgetting this one header is the most frequent mistake of all.

**A rare trap with nginx:** it makes the mark for "still the same?" (the *ETag*) from the time and the size of the file, not from the content. If your build gives all files one fixed time, a new `index.html` of the same size counts as the old one. Then send `no-store` for this one file.

**The white page after an update.** A guest opened the page yesterday. Today you deploy. He clicks "Menu", and his old program asks for `Menu-BNdIUDjq.js`. This file has disappeared with the old container:

`Failed to fetch dynamically imported module`

Three ways to help, and the first two fit together:

1. Keep the old files of the last days beside the new ones. Easy with a bucket: upload, do not delete at once. With an nginx image, the new container has only the new files. So take the old ones out of the last image. This line stands **before** the `COPY` of the new files:

   ```dockerfile
   COPY --from=registry.example.com/guest:previous /usr/share/nginx/html/assets /usr/share/nginx/html/assets
   ```

   The pipeline gives the running version the name `previous` before it builds. Since each file has its hash in the name, old and new ones do not disturb each other. The folder grows with each release, so begin again from zero now and then, or use a bucket if you deliver often. Before the very first release, `previous` does not exist, and the build stops with `not found`. Give any version this tag once by hand.
2. The program catches this error and loads the page again. The developers must write this, with **one** try only. If the file is really missing, the page would otherwise load itself again for ever.
3. In a rolling update with several copies: first the files, then `index.html`. If old and new containers answer in turn, a new `index.html` can meet an old container without the new files.

**Two caches that a rollback does not reach:**

- **A CDN also keeps errors.** If somebody asks for a new file ten seconds too early, the CDN may remember the 404 for minutes, for everybody. Delete this address from the CDN now, and set the time for errors to a few seconds.
- **A service worker** is a small script that stays **in the browser** and answers from its own store, even without a network. Web pages that you can install like an app have one. If it is wrong, neither the CDN nor your old version helps, because the browser does not ask you for the pages any more. Only for the file of the worker itself, it still asks. This is the way out: deliver a new worker under **the same name** (mostly `sw.js`) that empties the store. For the future: `no-cache` for `sw.js`. And ask each team if they use one.

### Settings: the finished file

`import.meta.env.VITE_API_URL` in the code is **replaced by its value during the build**. After that, there is no variable any more. `docker run -e VITE_API_URL=...` changes nothing.

If the variable is missing in the build, no error appears: the word `undefined` is then a part of the addresses. Let the pipeline stop if a required one is empty.

| Tool | Which variables get into the files? |
| --- | --- |
| Vite | Only with the prefix `VITE_` |
| Create React App | `REACT_APP_` |
| Next.js | `NEXT_PUBLIC_` |
| Angular | No variables, but files `environment.*.ts` |

The prefix is a warning sign: **"this will be public"**. A developer who gives a password this prefix "because otherwise it does not work" has published it.

**Angular** builds for production if you say nothing. For the test stage, you must name it: `ng build --configuration staging`. In `angular.json`, the entry `fileReplacements` of this configuration exchanges the environment file. If it is missing, your test page writes into the **production** API.

So how can one image serve test and production?

| Way | Idea |
| --- | --- |
| **The same address for all** | The program asks `/api`, on its own host. The web server passes `/api` on to the right place. No setting needed, and no CORS. **The best way if possible** |
| **A small file at run time** | `config.js` is written when the container starts, and loaded before the program. You do this in the lab |
| One build for each stage | Simple. But then you never test the exact files that go to production |

This is the best way in nginx. `/api/` gets a block of its own. Otherwise, the fallback answers the question for data with `index.html` and status 200:

```nginx
location /api/ {
    proxy_pass http://api:8080/;
}
```

The slash at the end of `proxy_pass` cuts off `/api`: from `/api/menu` becomes `/menu`. The address behind it may differ in test and production. In the lab, it comes from a variable.

**`host not found in upstream "api"`,** and nginx does not start: it looks up this name once, at the start. If the Service of the API does not exist yet, nginx ends. Create the Service first, or let the ingress send `/api` to the API directly.

**CORS**: a browser refuses by default that a page of `shop.example.com` reads answers of `api.example.com`. The API must allow it with a header. If page and API have the same **origin**, the problem does not exist. The origin is three things together: scheme, name and port. `http` instead of `https`, or port 8443, is already another one. The path does not count.

If cookies go along, the header must name the page **exactly**: `Access-Control-Allow-Origin: https://shop.example.com`, together with `Access-Control-Allow-Credentials: true` and `Vary: Origin`. A star is then forbidden. Take care with APIs that simply send back whatever origin asks: then every page on the internet may read the data of your users who are logged in. A fixed list belongs there.

Three more things that belong to it:

- **The cookie does not come along.** Cookies with `SameSite=Lax` or `Strict` are not sent with such calls from a page of another company domain. Then you need `SameSite=None; Secure`.
- **The script cannot read a header of the answer,** although you see it in the browser tools. Release it: `Access-Control-Expose-Headers: X-Total-Count`.
- **The header is there twice,** because both the API and the ingress set it. The browser refuses this. Set CORS in one place only.

### Under a path

If the page is not at `/` but at `/guest/`, the build must know it, because the paths in `index.html` begin with `/assets/`. Otherwise: a white page and many 404s. In Vite it is `base: '/guest/'`, in Angular `--base-href /guest/`.

Two more things must know the path. The part of the program that reads the address, the **router**, needs the same prefix (`basename="/guest"` in React Router). Otherwise the files load, but no page fits. And the web server needs the fallback for this path, with the files in a folder `guest`:

```nginx
location /guest/assets/ {
    try_files $uri =404;
    add_header Cache-Control "public, max-age=31536000, immutable";
}
location /guest/ {
    try_files $uri /guest/index.html;
}
```

The first block is important. The rule for `/assets/` from above does not fit here, because the scripts are now at `/guest/assets/`. Without this block, a missing script would get `index.html` again. nginx takes the block with the **longest** fitting beginning.

### Where to put it?

| Place | Good | Think of |
| --- | --- | --- |
| nginx in a container | Same way as all other services | Needs the configuration of this page |
| Bucket and CDN (S3 with CloudFront, and others) | Cheap, fast in the whole world | Fallback and headers are set there. After an update, the CDN must throw away its copy of `index.html` (*invalidate* it) |
| Cloudflare Pages, Netlify, Vercel | Everything is done for you | One more provider |

A **CDN** (*content delivery network*) keeps copies in many cities, near the users. In CloudFront, you invalidate a file like this: `aws cloudfront create-invalidation --distribution-id ID --paths /index.html`.

**A surprise with S3:** for a missing file, a private bucket answers **403**, not 404. It says "you may not know if this exists". Many people then set in CloudFront: "for 403 and 404, send `/index.html` with status 200". This is a fallback, but it also covers missing scripts and errors of the API. Better is a small CloudFront Function that changes only the addresses of pages.

**nginx in a strict cluster:** Kubernetes often demands a normal user and a read-only file system. nginx still wants to write its process number and some temporary files. So either take the image `nginxinc/nginx-unprivileged`, which writes only into `/tmp` and listens on 8080, or give the folders `/var/cache/nginx`, `/run` and `/tmp` an empty writable volume (`emptyDir`). Whether a normal user may open port 80 depends on the cluster (Docker allows it, others do not). So use 8080 in the container, in the checks and as the target of the Service.

Scripts at the start need a writable place too. Our `40-config.sh` writes `config.js` into the folder of the page, and templates are written into `/etc/nginx/conf.d`. In a strict cluster, neither works. Even worse: the script ends with an error, and then the container ends too. So remove `40-config.sh` from the image, mount `config.js` from a ConfigMap instead, and give `/etc/nginx/conf.d` an `emptyDir` if you use templates.

### Headers that protect

A frontend should at least have a **Content-Security-Policy** (CSP). It says from where the page may load things, so that a foreign script has less power. One example:

```text title="Example"
Content-Security-Policy: default-src 'self'; connect-src 'self' https://api.example.com; img-src 'self' https://cdn.example.com
```

| Part | For |
| --- | --- |
| `default-src 'self'` | Everything that is not named: only from our own address |
| `connect-src` | Which APIs the program may call |
| `img-src`, `style-src`, `script-src` | Pictures, styles, scripts |

A script that stands directly **in** the HTML (*inline*) is then blocked. The simplest repair is to move it into a file of its own. Or put its hash into the rule (`'sha256-...'`), and calculate it again after each change. You may also read of a *nonce*: a random value in the header and in the tag, new for **every** answer. This needs a server that makes each page. For finished files on a bucket, take the hash.

**Who may show your page in a frame?** Attackers lay an invisible copy of your page over their own, and the visitor clicks in yours without knowing (*clickjacking*). `X-Frame-Options: DENY` forbids it. If one partner may do it, use the CSP: `frame-ancestors 'self' https://portal.partner.example`, and remove `X-Frame-Options`, which cannot name a partner.

A script of another company has all rights of your page. `<script src="..." integrity="sha384-..." crossorigin="anonymous">` lets the browser refuse the file if its content has changed. This is called **Subresource Integrity**. If the company changes its file often, keep a checked copy on your own server.

How to introduce a CSP without breaking the page? Begin with `Content-Security-Policy-Report-Only`, which only reports. The developers must help: some libraries need exceptions. If one wants `'unsafe-eval'`, ask first whether it can be built in another way (Vue: compile the templates in the build), because this weakens the rule for the whole page. And set the CSP in one place only: with two headers, a file must be allowed by **both**.

A trap in nginx: `add_header` in a `location` **removes** all `add_header` lines of the level above. If you set security headers in `server` and a cache header in `location`, the security headers are gone there.

A second one: without the word `always` at the end, nginx leaves the header out in error answers (4xx, 5xx). So a simple 502 of the API looks like a CORS error in the browser. Read the status in the log first.

## Worked example

**Problem:** "After the update at 14:00, about five percent of the users have a white page. After one reload, it works."

1. **White page** in a frontend: a script is missing or has an error. The server log is the first place: many `404` for `/assets/Menu-BNdIUDjq.js`.
2. Is this file in the new version? `ls /usr/share/nginx/html/assets` says no. The new one is `Menu-Dq81xYzA.js`.
3. So who asks for the old name? People who had the page open before 14:00. This explains the five percent, and why a reload helps.
4. **Is `index.html` cached?** `curl -I` shows `Cache-Control: no-cache`. Good. Otherwise, it would be many more, and for longer.
5. **Now:** put the files of the last version back beside the new ones, with the `COPY --from` line from above. The 404s stop.
6. **For the future:** the pipeline keeps the files of the last three versions, and the developers catch the error and load the page again.

## Demo lab

Files are in
[`labs/programming/deploying/11-react`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/11-react).

```bash norun
cd ~/learn/labs/programming/deploying/11-react
./setup.sh
```

**1. Build it, with a secret in the environment.** A developer has written `import.meta.env.VITE_SHOP_KEY` in the code. `env NAME=value` sets a variable for one command:

```bash
cd guest
../node.sh npm ci 2>&1 | grep added
../node.sh env VITE_SHOP_KEY=sk-1234 npm run build | grep -v '^$'
du -sh node_modules dist
```

```text
added 19 packages, and audited 20 packages in 989ms
> guest@1.0.0 build
> vite build
vite v8.4.6 building client environment for production...
transforming...
✓ 16 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                  0.33 kB │ gzip:  0.22 kB
dist/assets/Menu-BNdIUDjq.js     0.18 kB │ gzip:  0.15 kB
dist/assets/index-CZnzb5gC.js  220.50 kB │ gzip: 69.25 kB
✓ built in 160ms
49M	node_modules
236K	dist
```

49 MB of tools have made a folder of 236 KB. Only this folder goes online.

**2. Find the secret.**

```bash
grep -rlo 'sk-1234' dist
```

```text
dist/assets/index-CZnzb5gC.js
```

(`-r` searches in folders, `-l` prints only the names of the files.) This file goes to each visitor. A search robot needs a second to find it.

**3. The usual nginx, and F5 on /menu.**

```bash
docker run -d --name plain -p 8121:80 -v "$PWD/dist:/usr/share/nginx/html:ro" nginx:1.30-alpine
sleep 1
for path in / /menu; do curl -s -o /dev/null -w "$path %{http_code}\n" http://localhost:8121$path; done
curl -sI http://localhost:8121/ | grep -i cache-control || echo "no Cache-Control header"
docker rm -f plain
```

```text
1040ba92706c47ccd18d522e7be08497812578e1587e073b8cc2afaccea462a0
/ 200
/menu 404
no Cache-Control header
plain
```

Without the header, each browser guesses how long it keeps `index.html`.

**4. The good configuration.** Look at the three important files:

```bash
cat Dockerfile nginx.conf 40-config.sh
```

```text
FROM node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.30-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY 40-config.sh /docker-entrypoint.d/
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
server {
    listen 8080;
    root /usr/share/nginx/html;

    gzip on;
    gzip_types text/css application/javascript application/json image/svg+xml;

    # The names of these files change with their content, so a browser may keep them for a year.
    location /assets/ {
        try_files $uri =404;
        add_header Cache-Control "public, max-age=31536000, immutable";
    }

    # Everything else: a file, if there is one. If not, the page itself.
    location / {
        try_files $uri /index.html;
        add_header Cache-Control "no-cache";
    }
}
#!/bin/sh
# Runs at the start of the container and writes the settings for the browser.
echo "window.config = { branch: \"${BRANCH:-branch not set}\" };" > /usr/share/nginx/html/config.js
```

First comes the Dockerfile: build with Node.js, then copy `dist` and two files into an nginx image. After it, the configuration of nginx, and the small script. nginx images run all scripts in `/docker-entrypoint.d/` at the start. `${BRANCH:-text}` means: the variable, or this text if it is not set. Build and start:

```bash
cd ..
docker build -q -t guest guest
docker run -d --name guest -p 8120:8080 -e BRANCH=market guest
sleep 1
for path in / /menu /assets/old-file.js; do curl -s -o /dev/null -w "$path %{http_code}\n" http://localhost:8120$path; done
curl -sI http://localhost:8120/ | grep -i cache-control
script=$(curl -s http://localhost:8120/ | grep -o '/assets/index[^"]*')
curl -sI http://localhost:8120$script | grep -i cache-control
```

```text
sha256:6452f36d6a1cde731a4cf878ce9c12901ec6c6a58e972da584fa57ec411671c9
74d59a3ddc77e83081205b517c068a5a19345d5b96b70879601c2582cbbc6ea5
/ 200
/menu 200
/assets/old-file.js 404
Cache-Control: no-cache
Cache-Control: public, max-age=31536000, immutable
```

Now open `http://localhost:8120/menu` in your browser. It works, also with F5. Open the developer tools (F12), then *Network*, and look at the files and their headers.

**5. The same image for another branch.**

```bash
curl -s http://localhost:8120/config.js
docker rm -f guest
docker run -d --name guest -p 8120:8080 -e BRANCH=harbour guest
sleep 1
curl -s http://localhost:8120/config.js
```

```text
window.config = { branch: "market" };
guest
3052d0791d36000c139483ed5f5e8f9b77b2411d9dbfbf811147f2f3eb3e68c4
window.config = { branch: "harbour" };
```

Reload the page in the browser: the large heading now says "harbour", without a build. (The text in the tab of the browser always stays "Blue Cup".) Only do this with settings that everybody may see.

**6. Compression.** `-H` sends a header, here "I understand gzip", as every browser does:

```bash
script=$(curl -s http://localhost:8120/ | grep -o '/assets/index[^"]*')
curl -s -o /dev/null -w 'normal: %{size_download} bytes\n' http://localhost:8120$script
curl -s -o /dev/null -H 'Accept-Encoding: gzip' -w 'gzip: %{size_download} bytes\n' http://localhost:8120$script
```

```text
normal: 220506 bytes
gzip: 80745 bytes
```

The build in step 1 promised 69 KB, and here it is 81 KB. nginx packs each time, so it packs quickly and less tightly. The proof that packing is on is the header `Content-Encoding: gzip` in the answer. Modern browsers and CDNs also know **Brotli** (`br`), which packs a bit better. A CDN has a switch of its own for this.

**7. The API under the same address.** We start a tiny API and an nginx that passes `/api/` on to it. The folder `with-api` holds a **template**: the nginx image replaces `${API_ADDRESS}` by the variable at the start.

```bash
cat with-api/default.conf.template
docker network create guest-net > /dev/null
docker run -d --name api --network guest-net node:24-slim node -e 'require("http").createServer((q, a) => a.end("the API got " + q.url + "\n")).listen(8080)'
docker run -d --name guest-api --network guest-net -p 8123:8080 -e API_ADDRESS=api:8080 -v "$PWD/with-api:/etc/nginx/templates:ro" guest
sleep 2
curl -s http://localhost:8123/api/menu
curl -s -o /dev/null -w '/menu %{http_code} %{content_type}\n' http://localhost:8123/menu
```

```text
server {
    listen 8080;
    root /usr/share/nginx/html;

    # Questions for the API: pass them on. The address comes from the variable API_ADDRESS.
    location /api/ {
        proxy_pass http://${API_ADDRESS}/;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /assets/ {
        try_files $uri =404;
    }

    location / {
        try_files $uri /index.html;
    }
}
2ecce865c61d16a6c8d8a6bea72224d99a9032425f8a5baadb0b830e0b30e455
a22340665401d4b83102c2343d9d82bf888648c95b64df190df2b9e9d790781a
the API got /menu
/menu 200 text/html
```

`/api/menu` arrived at the API as `/menu`, and `/menu` is still a page. In production, only `API_ADDRESS` is another one. The program in the browser knows nothing of it.

**8. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. Where does the code of a React application run after the deployment?
2. What do the strange letters in `index-CZnzb5gC.js` mean?
3. What does the prefix `VITE_` tell you about a variable?

**Apply**

4. An Angular project has the name `desk`. Which folder do you copy into the nginx image?
5. Write the `Cache-Control` header for `index.html` and for files in `/assets/`.
6. Write the nginx line for the SPA fallback.

**Troubleshoot**

7. You start the container with `-e VITE_API_URL=https://test.example.com`. The page still asks the production API. Why?
8. The console of the browser says: `responded with a MIME type of "text/html"` for a script. What did the server do?
9. The page is moved from `/` to `/guest/`. It stays white, and there are 404s for `/assets/...`. What is missing?

**Design**

10. A developer needs the key of a paid map service in the frontend. What do you answer?
11. Two stages, test and production, one image. Which way do you choose for the address of the API?
12. How does your pipeline deliver a new version into a bucket, so that nobody sees a white page?

<details>
<summary>Solutions</summary>

1. In the browser of each user.
2. A hash of the content. If the content changes, the name changes.
3. Its value is written into the files during the build, and is public.
4. `dist/desk/browser/`
5. `no-cache`, and `public, max-age=31536000, immutable`.
6. `try_files $uri /index.html;`
7. The value was fixed during the build. The files do not ask for variables.
8. The file is missing, and the fallback has sent `index.html` instead of a 404.
9. The `base` setting in the build, `base: '/guest/'`.
10. Everybody will be able to read it. Two good ways: a key that the provider intends for browsers, limited to your address and with an upper limit for the costs. Or the call goes through your API, which keeps the key.
11. The best way is `/api` on the same host, passed on by the web server. If this is not possible, a file such as `config.js`, written at the start.
12. First upload the new files in `assets/`, without deleting the old ones. Then `index.html`. Then invalidate `index.html` in the CDN. Delete files that are older than some weeks later.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`.

**What the user reports:** "I wrote my own Dockerfile. First it does not build. My colleague had it running once, but then F5 did not work, and the heading was wrong."

It is right when the large heading on the page says "Blue Cup, airport", also after F5 on `/menu`. There are three faults. In this version, the branch comes from `VITE_BRANCH`, not from `config.js`.

```bash norun
docker build -t guest:broken broken
docker rm -f broken; docker run -d --name broken -p 8122:80 -e VITE_BRANCH=airport guest:broken
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8122/menu
docker exec broken grep -rlo airport /usr/share/nginx/html
```

<details>
<summary>Solution</summary>

1. `"/app/build": not found`. This is the folder of the old Create React App. Vite writes to `dist`. Correct the `COPY` line.
2. `/menu` gives 404. The usual configuration of nginx has no fallback. Copy the good `nginx.conf` into `broken/`, add `COPY nginx.conf /etc/nginx/conf.d/default.conf`, and use port 8080: `-p 8122:8080`.
3. The heading says "branch not set", and `grep` finds nothing. `-e` at the start is too late. The value must be there during the build:
   ```bash norun
   docker build -t guest:broken --build-arg VITE_BRANCH=airport broken
   ```
   The Dockerfile already has the line `ARG VITE_BRANCH`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Where does a React SPA run?
- On the web server
+ In the browser of the user
- In the database
! The server only hands out files.

? `VITE_DB_PASSWORD` is used in the code of the frontend. Who can read the password?
- Only the administrator
- Nobody, it is compiled
+ Every visitor
! It stands in the JavaScript file as plain text.

? Type the folder with the result of a normal Vite build.
~ dist
~ dist/
! Create React App used `build`.

? F5 on `/menu` gives 404, clicking works. What is missing?
+ The fallback to `index.html`
- A file `menu.html`
- A Node.js process
! `try_files $uri /index.html;`

? Which file must not be cached for a long time?
- `assets/index-CZnzb5gC.js`
+ `index.html`
- A picture with a hash in its name
! It has the names of the current scripts in it.

? What does `Cache-Control: no-cache` mean?
- Never store it
+ Store it, but ask each time whether it is still valid
- Store it for one hour
! "Never store it" would be `no-store`.

? Can you change `VITE_API_URL` with `docker run -e`?
- Yes
+ No, it was fixed by the build
! Use one address for all, or a file that is written at the start.

? A missing script gets `index.html` as an answer. Which status code would be right? Type it.
= 404
! Exclude `/assets/` from the fallback.

? `npm run dev` in production is ...
- fast and simple
+ wrong, it is a tool for developers
- needed for React
! Build, then hand out the files.

? Which folder has the result of `ng build` for the project `desk`?
- `build/`
- `dist/`
+ `dist/desk/browser/`
! Angular adds two levels.
```

## Common mistakes

- **Secrets with a public prefix.**
- **`index.html` in the cache** of the browser or of the CDN.
- **Deleting old files at the moment of the update.**
- **The fallback for everything**, also for scripts and for `/api`.
- **Running the development server** in the cluster.

## In production

- **Errors happen on the phones,** and your server log is empty. A tool such as Sentry collects them in the browser and sends them to you.
- **An old browser shows a white page after an update of the tools:** `Unexpected token`. The build has a target, the oldest browsers it writes for (`build.target` in Vite, `browserslist` elsewhere). A new version of the tool can raise it. Even Sentry does not start there, so nobody tells you. Fix the target, and test the oldest browser that you support.
- **"Core Web Vitals"** are measurements of how fast a page feels to real users. Good values: the largest part is visible after 2.5 seconds (LCP), an answer to a click after 200 ms (INP), and almost nothing jumps (CLS up to 0.1). The size of the JavaScript is the largest factor. Some teams stop the pipeline if the main file grows over a limit.
- **Scan for secrets** in `dist/`, not only in the source code.

## The same idea in other languages

- **Built once, delivered as files:** this site here is made in the same way. [Hugo and other generators](/programming/deploying/16-more-languages/) do it too.
- **A frontend inside of a server:** Spring Boot in [Java](/programming/deploying/05-java-applications/), [.NET](/programming/deploying/07-dotnet-basics/) and [Go](/programming/go/) can hand out the `dist` folder themselves. Then it is one image, and the API has the same address. The rules for the cache stay the same.

## Oral questions

1. *How do you deploy a React application?* Strong answer: build stage, folder, web server or bucket, fallback, headers, no Node.js at run time. ([The basics first](#the-basics-first))
2. *Some users have a white page after an update. Why?* Strong answer: old page, names with a hash, missing pieces, what you do now and later. ([Caching](#caching-the-names-with-the-strange-letters))
3. *How does one image serve several stages?* Strong answer: values are fixed by the build, same address with a proxy, or a file at the start. ([Settings](#settings-the-finished-file))
4. *Can a frontend have a secret?* Strong answer: no, and what the API is for. ([Mental model](#mental-model))
5. *How do you see whether a project needs a server?* Strong answer: `package.json`, the frameworks, their configuration. ([Is it a frontend or a server?](#is-it-a-frontend-or-a-server))

## Cheat sheet

| Task | How |
| --- | --- |
| Build | `npm ci && npm run build` |
| Fallback in nginx | `try_files $uri /index.html;` |
| Scripts in nginx | `location /assets/ { try_files $uri =404; }` |
| Cache for scripts | `public, max-age=31536000, immutable` |
| Cache for `index.html` | `no-cache` |
| Search for secrets | `grep -r 'KEY' dist` |
| Under a path | Vite `base`, Angular `--base-href` |

| Sign | First thought |
| --- | --- |
| 404 after F5 | Fallback |
| White page, 404 for `/assets/` | Wrong `base`, or old files deleted |
| `MIME type of "text/html"` | Fallback answers for a missing script |
| Old version stays | `index.html` in a cache |
| Variable has no effect | It was needed at build time |
| `blocked by CORS policy` | Page and API on different hosts |

## Primary sources

- [Vite: building for production](https://vite.dev/guide/build) and [environment variables](https://vite.dev/guide/env-and-mode)
- [Sunsetting Create React App](https://react.dev/blog/2025/02/14/sunsetting-create-react-app)
- [Angular: deployment](https://angular.dev/tools/cli/deployment)
- [MDN: Cache-Control](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cache-Control)
- [nginx: `try_files`](https://nginx.org/en/docs/http/ngx_http_core_module.html#try_files)

```next
The database has a new password, and the page has none. Lena tells every new colleague: "A frontend can keep no secret."
A week later, the airport café sends its page. It is React as well, so you copy the folder into nginx, as always. But this time, there is no `dist`, and somebody has written database queries **inside of a React component**. "You said that this can never work," says Lena. Did you?
/programming/deploying/12-nextjs/ | Next.js and other full-stack frameworks
```
