---
title: Node.js basics for operations
description: The event loop, package.json and versions, npm, pnpm and Yarn, install scripts, native modules, TypeScript, and a clean image.
sidebar:
  order: 9
---

*Tested with Node.js 24.24, npm 11.21 and 12.2, and Docker 29.10 on Linux.*

```story
The market café brings a program for orders. The code is 45 lines long. You can read it in five minutes.
Next to it is a folder with the name `node_modules`. It has 57 MB. "Who wrote all this?" asks Lena.
You count: about a hundred packages, written by people whom nobody at the café has ever met. "And we run it?" "We do," you say. "The question is only, how carefully."
```

```guess
? `npm install` downloads a library that somebody published five minutes ago. What can this library do on your build machine before your program has ever started?
- Nothing, it is only text
- It can slow down the build
+ It can run any command, if its install scripts are allowed
! Packages can bring commands that run while they are installed. For many years, npm ran them without a question. Attackers used this to steal passwords from build machines. Since 2026, npm 12 blocks them, and this creates a new fault that you will meet in the lab.
```

## The basics first

**JavaScript** was made for web pages: it ran only in the browser. **Node.js** takes the JavaScript engine of the browser Chrome, called **V8**, and lets it run on a server.

Node.js has one habit that explains nearly everything about it. It has **one** worker for your code. Compare two cafés:

```scene
title One waiter who never waits
g1 person 0,0 "Guest 1"
g2 person 0,2 "Guest 2"
w person 50,1 "The waiter" "one thread"
k tower 100,1 "Kitchen" "database, network, disk"
step Guest 1 orders. The waiter carries the order to the kitchen. | g1>w "order" blue ; w>k "order 1" blue | hi w
step He does **not** wait there. He goes to guest 2 at once. | g2>w "order" green ; w>k "order 2" green | hi w
step The kitchen rings, and he carries out the finished plate. | k>w "ready 1" orange ; w>g1 "plate" orange | hi g1
step But if guest 1 says "please calculate my taxes", he sits down and calculates. Now **nobody** in the café is served. | g1>w "taxes" red | hi w
```

The round "take an order, pass it on, look whether something is ready" is the **event loop**. One waiter can serve thousands of guests, as long as each step is short. That is why Node.js is good at waiting for many things, and bad at long calculations.

The other half of the story is **npm**, the *package manager*. The library of public packages has millions of entries, more than any other language. A small program usually
brings a hundred of them.

:::tip[First visit?]
Do steps 1 to 5 of the [lab](#demo-lab), then read [versions and lock file](#version-numbers-and-the-lock-file) and [install scripts](#install-scripts). TypeScript and native modules can wait.
:::

## Why this matters

Three real kinds of trouble:

- **"The build was green, and the service does not start."** An install script was blocked, or the compiled part was made for another system.
- **"We changed nothing, and today it is broken."** Somebody used `npm install` instead of `npm ci`, and a library got a new version overnight.
- **"Our keys were stolen."** In 2025 and 2026, attackers took over accounts of well-known npm authors several times. The false versions searched the build machines for passwords. They were online only for some hours. Who installed with a lock file, without scripts, and with a waiting time for new versions, was safe.

## Objectives

After this page you can:

- explain the event loop, and what blocks it
- read a `package.json` and say how to build and start the program
- choose the right install command for npm, pnpm and Yarn
- handle install scripts and native modules
- run or build TypeScript
- write an image without development tools

## Prerequisites

- [From code to a running service](/programming/deploying/01-from-code-to-service/)
- [Container images](/programming/deploying/02-container-images/)

## Mental model

```mermaid
flowchart LR
  subgraph B["Build"]
    P["package.json<br/>package-lock.json"] -->|npm ci| N["node_modules<br/>all packages"]
    T["src/*.ts<br/>TypeScript"] -->|tsc| D["dist/*.js<br/>JavaScript"]
    N --> T
  end
  subgraph R["Run"]
    D2["dist/*.js"] --> V["node"]
    N2["node_modules<br/>without devDependencies"] --> V
  end
  D --> D2
```

Two things go to the server: your JavaScript, and those packages that are needed **at run time**. TypeScript and other tools stay in the build.

## In depth

### Versions of Node.js

| Version | Support until |
| --- | --- |
| 22 | April 2027 |
| 24 | April 2028 |
| 26 | April 2029 |

(As of December 2026.)

Until 26, only even versions got long-term support. **From 27 on, this changes:** there is one new version per year, and each one gets long-term support. 27 appears in April 2027 and becomes LTS in October 2027.

Where does the project say which one it wants? In `engines` of `package.json`, `.nvmrc` or `.node-version`. `engines` is only a warning for npm, unless `engine-strict=true` stands in the file `.npmrc`. On laptops, the program `nvm` keeps several versions and reads `.nvmrc`. An image has exactly one.

### package.json, line by line

```json
{
  "name": "orders",
  "version": "2.1.0",
  "type": "module",
  "engines": { "node": ">=24" },
  "scripts": {
    "build": "tsc",
    "start": "node dist/server.js"
  },
  "dependencies": { "express": "^5.0.0" },
  "devDependencies": { "typescript": "^7.0.0" }
}
```

| Line | Meaning |
| --- | --- |
| `type` | `module` means the modern way to load files (`import`). Without it, the old way (`require`) |
| `scripts` | Short names for commands. `npm run build` runs `tsc`. For `start` and `test`, you can leave out `run` |
| `dependencies` | Needed at run time |
| `private: true` | `npm publish` refuses. So an internal service cannot land on the public npm by mistake |
| `devDependencies` | Needed only for building and testing |

A command in `scripts` finds programs in `node_modules/.bin`. So `tsc` works there, and not in your own shell. In the shell, write `npx tsc`.

A start command may contain `node --env-file=.env server.js`. It reads settings from a file. A variable that is already set **wins** over the file. In an image, this file should not exist, and then Node.js does not start at all. `--env-file-if-exists` allows it to be missing.

**`import` and `require`:** two ways to load a library, called **ESM** and **CommonJS**. If you see `require is not defined in ES module scope` or `Cannot use import statement outside a module`, a file is read in the wrong way. Look at `type`, and at the endings `.mjs` (always modern) and `.cjs` (always old).

Two more messages belong here:

- **`ERR_REQUIRE_ESM`:** a new library exists only in the modern form, and an old Node.js cannot load it with `require`. Versions from 22.12 on can. So the best answer is a supported Node.js. For a short time, the last older version of the library helps too. Or the developers load it with `await import('NAME')`, which old versions can do.
- **`ERR_MODULE_NOT_FOUND` for a file of your own project, which is there:** in the modern form, Node.js wants the full name with the ending, `./utils/money.js` and not `./utils/money`. Some developer tools guess the ending, so it worked on the laptop. The developers must write it. With `"module": "nodenext"` in `tsconfig.json`, the compiler reminds them.
- **`Cannot find module '@/db/client'`:** a short name from `paths` in `tsconfig.json`. Only the TypeScript tools know it. `tsc` checks it and leaves it as it is, and `node` does not know what to do with it. The developers rewrite it in the build (a bundler, or `tsc-alias`), or use `imports` in `package.json`, which Node.js understands. There, the names must begin with `#`, for example `#db/client`.

### Version numbers and the lock file

A version has three numbers, `MAJOR.MINOR.PATCH`. The sign before it is a permission:

```boxes
title What may be installed?
row ^5.1.2
seg 5.1.2 up to 5.99.99 | the default | orange
row ~5.1.2
seg 5.1.2 up to 5.1.99 | only patches | blue
row 5.1.2
seg exactly this one | | green
```

So `^5.0.0` in `package.json` is not a version. It is a **wish**. What was really installed stands in `package-lock.json`, with a checksum for each package, also for the packages of the packages. It also has the complete **address** of each download (`resolved`), and `npm ci` uses it. By itself, npm exchanges only the addresses of the public registry for yours. So after a move from one private registry to another, the old address is still asked. The line `replace-registry-host=always` in `.npmrc` changes this. Do not make the lock file new for it, because this could bring other versions. And a strange server in a changed lock file is a warning sign in a review.

| Command | What it does | Where |
| --- | --- | --- |
| `npm install` | Fulfils the wishes, and **may change the lock file** | On the laptop of the developer |
| `npm ci` | Installs **exactly** the lock file. Deletes `node_modules` first. Stops if the two files do not fit | In pipelines and images |
| `npm ci --omit=dev` | The same, without `devDependencies` | For the final image |

`ci` stands for *clean install*. **`NODE_ENV=production` has the effect of `--omit=dev`.** If it is set too early, the build tools are missing: `tsc: not found`. At run time, the variable is important: Express then keeps its page templates in memory and shows no source code in error pages, and many libraries choose their fast version. Node.js never sets it by itself. You write it in the Dockerfile.

**`ERESOLVE unable to resolve dependency tree`:** some packages want a certain **neighbour**. A calendar says, for example: "I need React 18 beside me". This is a **peer dependency**. If your project has React 19, npm stops. The good way is a newer calendar, or another one. `--legacy-peer-deps` ignores the wish. It is only a loan: test well, and pay it back soon.

Useful questions:

- `npm ls` shows what is installed. With `--all`, also the packages of the packages.
- `npm explain bindings` says why a package is there.
- `npm outdated` shows newer versions. *Wanted* fits the wish, *Latest* is the newest at all.
- `npm audit` compares with a list of known weaknesses. `npm audit --omit=dev` looks only at what goes to the server.
- **The weak package came along with another one,** and nobody repairs that one. `overrides` in `package.json` forces a version: `"overrides": { "qs": "6.17.2" }`. (In Yarn: `resolutions`.) Test it well. It is better to replace the abandoned package.
- **What stops a build, and what does not:** `npm warn deprecated` and `5 vulnerabilities` are only notes. The **first** line with `error` is the reason. The last line of Docker, `did not complete successfully`, is only the consequence.

### Three package managers

The lock file tells you which one the project uses. **Never mix them.** If you find two lock files, find out which one is real: look at `packageManager` in `package.json`, at the pipeline, the Dockerfile and the newest commits. Then **delete the other one**. Two lists always drift apart.

| | npm | pnpm | Yarn |
| --- | --- | --- | --- |
| Comes with Node.js | Yes | No | No |
| Lock file | `package-lock.json` | `pnpm-lock.yaml` | `yarn.lock` |
| In a pipeline | `npm ci` | `pnpm install --frozen-lockfile`, from 11 also `pnpm ci` | `yarn install --immutable` |
| Without dev tools | `--omit=dev` | `--prod` | `yarn workspaces focus --production` |
| Special | Simple | Stores each package only once, uses links. Strict | Version 1 is old. From 2 on, it may work without `node_modules` ("Plug'n'Play") |
| Settings | `.npmrc` | `pnpm-workspace.yaml`, `.npmrc` for registries | `.yarnrc.yml` |

**Yarn without `node_modules`:** the packages lie as zip files in a cache, and the file `.pnp.cjs` knows where. A normal `node server.js` finds nothing then. Since Yarn 4, this cache is in your home folder. For an image, write `enableGlobalCache: false` into `.yarnrc.yml`. Then it is in `.yarn/cache` of the project. Copy it into the image, together with `.pnp.cjs`, `.yarnrc.yml` and `package.json`, and start with `yarn node server.js`. Or write `nodeLinker: node-modules` into `.yarnrc.yml`, and everything is as usual.

`"packageManager": "pnpm@12.30.1"` in `package.json` fixes the version. The tool **Corepack** reads this line and gets the right one: `corepack enable`. It is a part of Node.js 24, but **not of 26**. There, install it first with `npm install -g corepack`.

**After a change to pnpm, `Cannot find module`:** npm puts all packages side by side into one folder. So the code can use a package that only came along with another one, and nobody notices. pnpm shows each project only what it has asked for. The fault was always there, and pnpm makes it visible. Add the missing package to `package.json`.

**Workspaces** (*monorepo*): one repository with several projects and one lock file at the top. An image for one of them must be built from the **top folder**, or the lock file is missing: `docker build -f apps/orders/Dockerfile .`

But a normal install at the top brings the packages of **all** projects. And if you copy only `apps/orders`, the links of pnpm lead to nowhere. pnpm can collect one project with everything it needs into a folder with real files. Do this in the build stage, and copy only `/out` into the last one:

```bash norun
pnpm --filter orders deploy --prod /out
```

`--filter` chooses the project, `deploy` collects it, and `--prod` leaves out the tools.

### Install scripts

A package may have commands that run when it is installed: `preinstall`, `install`, `postinstall`. Good packages use them to fetch or compile a part for your system. Bad ones use them to steal.

```scene
title Two kinds of packages with a script
r cloud 0,1 "Registry" "npmjs.com"
b server 50,1 "Build machine" "has keys and passwords"
g gear 100,0 "Good script" "fetches a part"
x bad 100,2 "Bad script" "reads the keys"
step `npm ci` fetches a hundred packages. | r>b "packages" blue | hi b
step Some bring a script. A good one gets a compiled file that the program needs. | b>g "runs" green | hi g
step A bad one searches for passwords and sends them away. | b>x "runs" red ; x>r "keys" red | hi x
step npm 12 runs neither, until somebody says "this one may". | | hi b
```

| Tool | What happens with scripts |
| --- | --- |
| npm 11 (in the images of Node.js 24 and 26) | They run. Newer releases print a warning |
| **npm 12** | **Blocked.** The list `allowScripts` in `package.json` allows single packages |
| pnpm 11 and 12 | Blocked, and an unanswered one is an **error**. The list is `allowBuilds` in `pnpm-workspace.yaml` |

:::caution
npm 12 blocks a script and prints a warning, but the command **succeeds** with exit code 0. The build is green. The program fails later, with something like `Could not locate the bindings file`.
With `npm ci --strict-allow-scripts`, an unanswered script is an error, and you see it at the right moment.
:::

Say yes for one package, and write it into `package.json`:

```bash norun
npm install-scripts ls
npm install-scripts approve better-sqlite3
```

The permission counts for **exactly this version**: `better-sqlite3@12.11.1`. After the next update, the script of the new version is blocked again, and the build is green again. We tested it. This is why `--strict-allow-scripts` belongs into the pipeline: it says at once `1 package(s) have install scripts not covered`. (`--no-allow-scripts-pin` allows all versions of a package. This is comfortable, but it also lets a stolen version in.)

**A waiting time** is the second protection. Most false versions are found in a few hours. `min-release-age=7` in `.npmrc` ignores versions that are younger than seven days (npm 11.10 and newer). pnpm waits one day by default.

### Native modules

Some packages contain not only JavaScript but also a part in C++ or Rust: databases, passwords, pictures. The file ends in `.node`. It fits **one system, one processor and one C library**.

| Error | Reason |
| --- | --- |
| `Could not locate the bindings file` | The script did not run, so the part was never fetched |
| `invalid ELF header` | Made on a Mac, runs on Linux |
| `Error loading shared library ld-linux-x86-64.so.2` | Made for Debian (glibc), runs on Alpine (musl) |
| `compiled against a different Node.js version` | Made for another version of Node.js |
| `gyp ERR! find Python` | There is no finished part, so it wants to compile. The slim image has no compiler |
| `ERR_OSSL_EVP_UNSUPPORTED` | An old build tool (webpack 4) uses a method that Node.js has refused since version 17. For a short time: `NODE_OPTIONS=--openssl-legacy-provider`, only in the build. For good: webpack 5 or Vite |
| `Could not load the "sharp" module using the linux-x64 runtime` | The part for this system is missing, see below |

**Parts that come as packages of their own.** `sharp` (pictures) and `esbuild` bring one small package for **each system**, marked as *optional*. npm takes the one that fits. If the lock file was made on a Mac in a wrong way, or if optional packages are left out, the one for Linux is missing, and npm says nothing. The program fails when it loads it. Repair: delete `node_modules` and the lock file, install again, and commit the new one. Or ask for it directly: `npm install --os=linux --cpu=x64 sharp`. A test that starts the finished image once finds this fault before your users do.

The answer is always the same: install **in the image where it will run**, or in one with the same base. For `gyp ERR! find Python`, use `node:24` for the build stage. It has Python and a compiler.

### TypeScript

**TypeScript** is JavaScript with notes about types: `price: number`. The compiler `tsc` checks the notes and then takes them away. The result is normal JavaScript.

There are two ways to run it:

| Way | How | Good to know |
| --- | --- | --- |
| Translate before | `tsc` writes `dist/*.js`, and `node dist/server.js` runs | The usual way. The settings are in `tsconfig.json`, and `outDir` is the target folder. If suddenly `dist/server.js` is missing and `dist/src/server.js` is there, somebody added a second source folder. Repair `rootDir` and `include` in `tsconfig.json`, not the start command |
| Direct | `node src/server.ts` | Node.js 24 takes the notes away by itself. It **does not check** them (for this, let the pipeline run `npx tsc --noEmit`: check, but write no files), and it refuses a few parts of the language, such as `enum` |

Since version 7, the TypeScript compiler is a native program, and about ten times faster than before. `ts-node` and `tsx` are older helpers for the direct way.

If a program is translated, an error shows lines of `dist/server.js`, not of your source. With **source maps** (`"sourceMap": true` in `tsconfig.json`) and `node --enable-source-maps`, you see the real lines.

### Private packages

`.npmrc` in the project says where packages come from:

```text title=".npmrc"
@bluecup:registry=https://npm.example.com/
//npm.example.com/:_authToken=${NPM_TOKEN}
```

The first line: all packages whose name begins with `@bluecup/` come from this address. The second one takes the password from the variable `NPM_TOKEN`. **The password itself never belongs in this file.** In a Dockerfile, give it as a build secret, as in [What must stay out](/programming/deploying/02-container-images/#what-must-stay-out).

## Worked example

**Problem:** you get a repository and must write its Dockerfile. You ask five questions.

1. **Which package manager?** There is `package-lock.json`, so npm.
2. **Which Node.js?** `engines` says `>=24`. You take `node:24-slim`.
3. **Is there a build?** `scripts.build` is `tsc`, and `outDir` in `tsconfig.json` is `dist`. So yes, and the tools are in `devDependencies`.
4. **Are there native modules?** `npm install-scripts ls` shows `better-sqlite3`. So never copy `node_modules` from outside, and use the same base image in all stages.
5. **How does it start?** `scripts.start` is `node dist/server.js`. You write this command directly, not `npm start`: npm would be process 1 and stand between Docker and your program.

```dockerfile
FROM node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:24-slim AS libraries
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

FROM node:24-slim
ENV NODE_ENV=production
WORKDIR /app
COPY package.json ./
COPY --from=libraries /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
USER node
EXPOSE 3000
CMD ["node", "dist/server.js"]
```

`package.json` goes along because of `"type": "module"`. Without it, Node.js would read the files in the old way.

You will also meet two other ways to a small image. Some teams have no stage `libraries`. They write `RUN npm prune --omit=dev` after the build, which removes the tools from `node_modules`, and copy the rest. Others **bundle** the whole server into one file, so that `node_modules` is not needed at all.

## Demo lab

Files are in
[`labs/programming/deploying/09-nodejs-basics`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/09-nodejs-basics).

```bash norun
cd ~/learn/labs/programming/deploying/09-nodejs-basics
./setup.sh
```

**1. Feel the event loop.** `loop.js` has three addresses. `/wait` waits three seconds, `/work` calculates for three seconds, and `/` answers at once. First, somebody waits, and you ask at the same time:

```bash
docker run -d --name loop -p 8111:3000 -v "$PWD/loop.js:/loop.js:ro" node:24-slim node /loop.js
sleep 1
curl -s http://localhost:8111/wait > /dev/null &
sleep 0.2
curl -s -w 'after %{time_total} seconds\n' http://localhost:8111/
wait
```

```text
9bc4cedcc4348740dfd0a305bc0c165022290b14c62033540c311c04eaeb30c9
hello
after 0.004995 seconds
```

Now somebody lets it calculate:

```bash
curl -s http://localhost:8111/work > /dev/null &
sleep 0.2
curl -s -w 'after %{time_total} seconds\n' http://localhost:8111/
wait
docker rm -f loop
```

```text
hello
after 2.799743 seconds
loop
```

The same `hello`, nearly three seconds late. The waiter was doing the taxes. (`&` puts a command into the background, `wait` waits for it.)

**2. Install.** `node.sh` runs a command in a container with Node.js, in the folder where you are:

```bash
cd orders
../node.sh npm ci 2>&1 | grep -E 'added|script|better'
du -sh node_modules
ls node_modules | wc -l
```

```text
added 114 packages, and audited 115 packages in 2s
npm warn install-scripts 1 package has install scripts not yet covered by allowScripts:
npm warn install-scripts   better-sqlite3@12.11.1 (install: prebuild-install || node-gyp rebuild --release)
npm warn install-scripts
npm warn install-scripts Run `npm install-scripts ls` to review, or `npm install-scripts approve <pkg>` to allow.
57M	node_modules
104
```

The program has six lines of dependencies, and more than a hundred packages arrive. (`ls` shows fewer than 114, because packages such as `@types/node` and `@types/express` share one folder, and some lie inside of others.) One of them brings a script. npm 11 runs it and warns.

Would you allow this script? Read the part in brackets:

```boxes
title install: prebuild-install || node-gyp rebuild --release
row part
seg install: | the moment: during the installation | gray
seg prebuild-install | fetch a finished part from the internet | green
seg or else | two bars mean: only if this fails | orange
seg node-gyp rebuild | compile it here. Needs Python and a compiler | red
```

This is a normal, honest script of a native module. A script that starts `curl` or a strange file `setup.js` would be a reason to look closer.

**3. Who brought this package?**

```bash
../node.sh npm explain bindings
../node.sh npm outdated
```

```text
bindings@1.5.0
node_modules/bindings
  bindings@"^1.5.0" from better-sqlite3@12.11.1
  node_modules/better-sqlite3
    better-sqlite3@"^12.0.0" from the root project
Package                Current   Wanted   Latest  Location                            Depended by
@types/better-sqlite3   7.6.13   7.6.13    9.6.0  node_modules/@types/better-sqlite3  app
@types/node            24.19.5  24.19.5  26.6.12  node_modules/@types/node            app
better-sqlite3         12.11.1  12.11.1   13.2.0  node_modules/better-sqlite3         app
```

In the table, `Current` is what is installed now, `Wanted` is the newest that fits the wish, and `Latest` the newest at all. `Location` is the folder. `Depended by` says who wants it. Here it is `app`, the name of the folder in the container.

`^12.0.0` allows 12.11.1 but not 13. A new main version is a decision for a person.

**4. Leave the tools at home.**

```bash
../node.sh npm ci --omit=dev 2>&1 | grep added
du -sh node_modules
```

```text
added 100 packages, and audited 101 packages in 1s
19M	node_modules
```

A third of the size. The rest was the TypeScript compiler and descriptions of types.

**5. The same with npm 12.** `npx -y npm@12` fetches this version and runs it once:

```bash
../node.sh npx -y npm@12 ci --omit=dev 2>&1 | grep -E 'added|install-scripts|better'
echo "exit code ${PIPESTATUS[0]}"
../node.sh node src/server.ts 2>&1 | grep -A1 Error:
```

```text
added 100 packages, and audited 101 packages in 1s
npm warn install-scripts 1 package had install scripts blocked because they are not covered by allowScripts:
npm warn install-scripts   better-sqlite3@12.11.1 (install: prebuild-install || node-gyp rebuild --release)
npm warn install-scripts
npm warn install-scripts Run `npm install-scripts ls` to review, or `npm install-scripts approve <pkg>` to allow.
exit code 0
Error: Could not locate the bindings file. Tried:
 → /app/node_modules/better-sqlite3/build/better_sqlite3.node
```

(`PIPESTATUS[0]` is the exit code of the first command in the pipe.) The installation was "successful", and the program is dead. Allow this one package:

```bash
../node.sh npx -y npm@12 install-scripts approve better-sqlite3
tail -4 package.json
../node.sh npx -y npm@12 ci --omit=dev > /dev/null 2>&1
../node.sh timeout 2 node src/server.ts
```

```text
Approved better-sqlite3:
  added better-sqlite3@12.11.1
  "allowScripts": {
    "better-sqlite3@12.11.1": true
  }
}
listening on port 3000
closed
```

You also saw Node.js run a TypeScript file directly.

**6. The wrong C library.** The same folder, but now in Alpine:

```bash
IMAGE=node:24-alpine ../node.sh node src/server.ts 2>&1 | grep -m1 Error | cut -c1-90
```

```text
Error: Error loading shared library ld-linux-x86-64.so.2: No such file or directory (neede
```

**7. Build the image and use it.**

```bash
cd ..
docker build -q -t orders orders
docker run -d --name orders -p 8110:3000 orders
sleep 2
curl -s 'http://localhost:8110/order?item=coffee&cups=10'
curl -s http://localhost:8110/
docker stop orders
docker logs orders
```

```text
sha256:cedfa953a56174fc92572ce91c7f60fcefa8ea6ec2d4de7b0ed0e9332c4c2db2
f74ef10563cbf77ab30510ef56ac913a7236ea8c1d15daeb647acfcc6f9226c0
10 x coffee: 31.5 euros
1 orders, Node.js v24.24.0
orders
listening on port 3000
closed
```

The tenth cup was free, and the program stopped cleanly.

**8. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What is the event loop, in one sentence?
2. Which versions may `~3.4.1` install, and which `^3.4.1`?
3. What is the difference between `npm install` and `npm ci`?

**Apply**

4. A repository has `pnpm-lock.yaml`. Which command installs in the pipeline?
5. Write the line for `.npmrc` that ignores versions younger than 3 days.
6. Which file and which field tell you the folder with the result of TypeScript?

**Troubleshoot**

7. `npm run build` says `sh: 1: vite: not found`. The Dockerfile has `ENV NODE_ENV=production` in its second line. Explain it.
8. After the update to npm 12, the build is green. The service says `Could not locate the bindings file`. What do you do?
9. The service answers in 5 ms. When somebody exports a large list, all others wait for four seconds. Why?

**Design**

10. A developer wants `COPY node_modules` in the Dockerfile, "because it saves time". Give two reasons against it.
11. Write three rules that protect your build machines against false packages.
12. A team wants to run `node src/server.ts` in production, without a build. What is good about it, and what do you ask for?

<details>
<summary>Solutions</summary>

1. One thread takes short pieces of work in turn, and does not wait for slow things but comes back when they are ready.
2. `~`: 3.4.1 up to the last 3.4. `^`: 3.4.1 up to the last 3.
3. `install` follows the wishes and may change the lock file. `ci` installs exactly the lock file, or stops.
4. `pnpm install --frozen-lockfile`, or `pnpm ci` from version 11.
5. `min-release-age=3`
6. `tsconfig.json`, `outDir`.
7. With this variable, `npm ci` leaves out `devDependencies`. `vite` is one of them. Set the variable only in the last stage, or use `--include=dev`.
8. `npm install-scripts ls`, check the package, `approve` it, commit `package.json`. Add `--strict-allow-scripts` to the pipeline, so that the build fails next time.
9. Writing the list is a long calculation in the only thread. The developers must cut it into pieces or move it to another thread.
10. Native modules of another system. Nobody knows whether the folder fits the lock file. Also, dev tools come along.
11. For example: only `npm ci` with a lock file. Scripts only for approved packages. A waiting time of some days. No passwords on the build machine that the build does not need.
12. Good: no build step, and errors show the real lines. Ask for: `tsc --noEmit` in the pipeline, because Node.js does not check types, and no parts of the language that Node.js refuses.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`.

**What the user reports:** "I made the Dockerfile shorter, one stage is enough. I also set the production mode, as everybody recommends. It does not build."

There are three faults in the folder `broken/`. The next one appears when the one before is repaired.

```bash norun
docker build -t orders:broken broken
docker run -d --name broken -p 8112:3000 orders:broken
sleep 1; curl -s 'http://localhost:8112/order?cups=10'; docker logs broken; docker rm -f broken
```

<details>
<summary>Solution</summary>

1. `npm ci can only install packages when your package.json and package-lock.json ... are in sync`. Somebody changed `express` to `^4.0.0` by hand. Write `^5.0.0` again. If the change was wanted, `npm install` must make a new lock file.
2. `sh: 1: tsc: not found`. `NODE_ENV=production` leaves out the tools. Move the `ENV` line to a place after the build, or better, take the Dockerfile with three stages.
3. The build is fine, but at the start: `Cannot find module '/app/dist/server.js'`. In `tsconfig.json`, `outDir` is `build`. Change it to `dist`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What blocks the event loop?
- Waiting for the database
+ A long calculation
- Many open connections
! Waiting costs nothing. Calculating keeps the only thread busy.

? Type the npm command for installing in a pipeline.
= npm ci
! It installs exactly what is in the lock file.

? `^2.3.0` is in `package.json`. Which version is forbidden?
- 2.3.5
- 2.9.0
+ 3.0.0
! `^` keeps the first number.

? Which option leaves out the development tools? Type it.
= --omit=dev
! `NODE_ENV=production` does the same, sometimes when you do not want it.

? npm 12 blocks an install script that nobody has approved. What is the exit code of `npm ci`, without further options?
+ 0
- 1
- 127
! It only warns. `--strict-allow-scripts` makes it an error.

? `Error loading shared library ld-linux-x86-64.so.2` in an Alpine container. Why?
- The file has no execute right
+ The native module was made for a system with glibc
- Node.js is too old
! Alpine uses musl. Install inside of the Alpine image.

? Which file ending has a native module? Type it with the dot.
= .node
! It is a compiled library.

? A project has the file `yarn.lock`. Which tool do you use?
- npm, it can do everything
+ Yarn
- The one that is installed
! The lock file decides.

? Does `node server.ts` check the types?
- Yes
+ No, it only takes the notes away
! For the check, run `tsc --noEmit`.

? Why do you write `CMD ["node", "dist/server.js"]` instead of `npm start`?
- It uses less disk
+ The program itself gets the stop signal
- npm is not in the image
! Otherwise npm stands between Docker and your program.
```

## Common mistakes

- **`npm install` in a Dockerfile.** Two builds on two days give two different programs.
- **No lock file in the repository**, "because it is so long".
- **`NODE_ENV=production` before the build.**
- **`npm audit fix --force`** without reading. It installs new main versions.
- **`CMD npm start`.**

## In production

- **A registry of your own** (Artifactory, Nexus, GitHub Packages, or a cloud service) stands between you and npmjs.com. It keeps copies, and it can refuse young or known bad versions.
- **Renovate or Dependabot** make a change request for each update, with your tests. This is better than a big update once a year.
- **Distroless images** for Node.js have no shell and no npm. They fit to the last stage of our Dockerfile.

## The same idea in other languages

- **One worker that never waits:** [`asyncio`](/programming/python/30-asyncio/) in Python and [`tokio`](/programming/rust/32-tokio/) in Rust have an event loop too. In Python, one normal waiting call such as `requests.get` inside of `async def` stops everybody, also `/health`. [Go](/programming/go/20-goroutines/) hides it: you write waiting code, and the runtime changes to another task.
- **Wish and lock file:** `go.mod` with `go.sum`, `Cargo.toml` with `Cargo.lock`, `pyproject.toml` with a lock file ([Python](/programming/python/17-environments/)). Maven in [Java](/programming/deploying/04-java-basics/) has fixed versions in the first file already.
- **Scripts during the installation:** Python packages can run code when they are built, and Rust has `build.rs`. Go refuses this completely.

## Oral questions

1. *Why can one thread serve thousands of users?* Strong answer: waiting is not work, the loop, and what breaks it. ([The basics first](#the-basics-first))
2. *What is the use of the lock file?* Strong answer: wish and result, checksums, `npm ci`. ([Version numbers and the lock file](#version-numbers-and-the-lock-file))
3. *How do you protect a build against bad packages?* Strong answer: lock file, scripts, waiting time, few passwords, own registry. ([Install scripts](#install-scripts))
4. *What is a native module, and what goes wrong with it?* Strong answer: compiled part, system, processor, C library, version. ([Native modules](#native-modules))
5. *Describe a good image for a TypeScript service.* Strong answer: stages, without dev tools, normal user, `node` as process 1. ([Worked example](#worked-example))

## Cheat sheet

| Task | Command |
| --- | --- |
| Install exactly | `npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable` |
| Without dev tools | `npm ci --omit=dev` |
| Why is it here? | `npm explain NAME` |
| Scripts: list, allow | `npm install-scripts ls`, `npm install-scripts approve NAME` |
| Fail on unknown scripts | `npm ci --strict-allow-scripts` |
| Known weaknesses | `npm audit --omit=dev` |
| Check types only | `npx tsc --noEmit` |

| Error | First thought |
| --- | --- |
| `EUSAGE ... are in sync` | Lock file and `package.json` do not fit |
| `tsc: not found`, `vite: not found` | Dev tools were left out |
| `Could not locate the bindings file` | Script blocked |
| `invalid ELF header`, `ld-linux` | Module of another system |
| `Cannot find module '/app/dist/...'` | Build missing, or another `outDir` |
| `require is not defined` | ESM and CommonJS mixed |

## Primary sources

- [The Node.js event loop](https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick)
- [Node.js releases](https://nodejs.org/en/about/previous-releases)
- [`npm ci`](https://docs.npmjs.com/cli/commands/npm-ci) and [`package.json`](https://docs.npmjs.com/cli/configuring-npm/package-json)
- [Breaking changes in npm 12](https://github.blog/changelog/2026-06-09-upcoming-breaking-changes-for-npm-v12/)
- [pnpm 11: new defaults](https://pnpm.io/blog/releases/11.0)
- [TypeScript in Node.js](https://nodejs.org/api/typescript.html)

```next
The order service runs, and only approved scripts may run with it. Lena reads the list of packages now, and has questions about nearly each one.
On Saturday, the market is full. The service gets slower and slower from 9 o'clock on. At 11:40 it ends with a long message about a "heap". It starts again, is fast, and at 14:20 it happens again. The server has 16 GB, and 12 of them are free. Who is running out of memory here?
/programming/deploying/10-nodejs-production/ | Node.js in production
```
