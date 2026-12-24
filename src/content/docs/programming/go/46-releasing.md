---
title: Building and releasing
description: From source code to a signed release. Programs for every system, containers of a few megabytes, versions, reproducible builds, checksums, signatures, and a pipeline that does it all.
sidebar:
  label: Building and releasing
  order: 46
---

*Tested with Go 1.27.5, Docker 29, GoReleaser 2.20 and Cosign 3.1 on Linux (x86-64). Time: about 2 hours.*

```story
"Does everyone have to install Go?" asks Mira. No. They get one file.
You send it to the new branch in Reykjavík. "Can't be opened," writes Þórdís. She has a Mac. So one for the Mac. "The antivirus says it's from an unknown publisher." And Tom, who has built the container: "It's 1.3 gigabytes. Is that right? The harbour has been downloading for an hour."
Then he asks something you have no answer to: "And how do I know that this file is really from you? And from which version of the code? I found three on the server, all called `coffee`."
```

```guess
? The official image `golang:1.27` has 1.3 GB. How large can a container with a finished Go web service be?
- About 500 MB
- About 80 MB
+ Under 10 MB
! For building, you need the compiler, Git, and a complete Debian. For running, you need one file. So one builds in the large image and throws it away. What isn't in the container needs no space, no updates, and has no security holes.
```

## The basics first

Three things make Go so pleasant here:

1. **A static program.** With `CGO_ENABLED=0`, everything is in one file: runtime, libraries, all. ([Why?](/programming/go/39-cgo-and-unsafe/#the-price-of-cgo))
2. **Cross compilation.** Your laptop builds for any system. Two variables are enough: `GOOS` (the system) and `GOARCH` (the processor).
3. **Build info.** Each program knows its version, its modules and its Git commit.

A small service that we'll now publish:

```bash
mkdir -p ~/code/coffee && cd ~/code/coffee
go mod init example.com/coffee
cat > main.go <<'END'
// Command coffee is a small web service.
package main

import (
	"context"
	"fmt"
	"log"
	"net/http"
	"os"
	"os/signal"
	"runtime"
	"runtime/debug"
	"syscall"
	"time"
)

// version is set by the release build, otherwise the build info counts.
var version = ""

func fullVersion() string {
	v, commit := version, "unknown"
	if info, ok := debug.ReadBuildInfo(); ok {
		if v == "" {
			v = info.Main.Version
		}
		for _, s := range info.Settings {
			if s.Key == "vcs.revision" {
				commit = s.Value[:7]
			}
		}
	}
	return fmt.Sprintf("coffee %s (commit %s, %s, %s/%s)", v, commit, runtime.Version(), runtime.GOOS, runtime.GOARCH)
}

func main() {
	if len(os.Args) > 1 {
		switch os.Args[1] {
		case "version":
			fmt.Println(fullVersion())
			return
		case "health": // for containers without curl
			resp, err := http.Get("http://127.0.0.1:8080/health")
			if err != nil || resp.StatusCode != http.StatusOK {
				os.Exit(1)
			}
			return
		}
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) { fmt.Fprintln(w, "ok") })
	mux.HandleFunc("GET /", func(w http.ResponseWriter, r *http.Request) { fmt.Fprintln(w, "One latte, please.") })
	s := &http.Server{Addr: ":8080", Handler: mux, ReadHeaderTimeout: 5 * time.Second}
	done := make(chan struct{})
	go func() {
		defer close(done)
		<-ctx.Done()
		last, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		if err := s.Shutdown(last); err != nil {
			log.Println("shutdown:", err)
		}
	}()
	log.Println("start:", fullVersion())
	if err := s.ListenAndServe(); err != http.ErrServerClosed {
		log.Fatal(err)
	}
	<-done // ListenAndServe returns at once, Shutdown only after the last request
	log.Println("stopped cleanly")
}
END
for target in linux/amd64 linux/arm64 windows/amd64 darwin/arm64; do
  out=coffee-${target/\//-}
  CGO_ENABLED=0 GOOS=${target%/*} GOARCH=${target#*/} go build -o $out .
  file $out | cut -d, -f1,2 | cut -c1-90
done
```

```text title="Example run"
go: creating new go.mod: module example.com/coffee
coffee-linux-amd64: ELF 64-bit LSB executable, x86-64
coffee-linux-arm64: ELF 64-bit LSB executable, ARM aarch64
coffee-windows-amd64: PE32+ executable (console) x86-64, for MS Windows
coffee-darwin-arm64: Mach-O 64-bit arm64 executable, flags:<|DYLDLINK|PIE>
```

Four systems, four files, one laptop. `go tool dist list` shows all the targets, more than 40.

```boxes
title Who needs what?
row build image, 1.3 GB
seg Debian | | gray | 5
seg compiler, Git, gcc | | orange | 6
seg src | source | blue | 1
seg exe | program | green | 1
row what runs, under 10 MB
seg program | | green | 1
seg certificates, time zones, one user | | purple | 3
```

:::tip[First visit?]
Read the [container](#a-container-of-a-few-megabytes) and [versions](#which-version-is-running-there), and take the finished Dockerfile. Signatures and the pipeline come when you publish something for others.
:::

## Why this matters

In many companies, "building and shipping" is the job that a DevOps engineer does most often. With Go, you can do it really well: a deployment of 10 MB is on every node in a second, a crash loop costs no gigabytes, and the security scanner finds nothing, because nothing is there. And since the attacks on SolarWinds, xz and various npm packages, customers ask: *what is in it, who built it, and from what?*

## Objectives

After this page you can:

- build programs for other systems and make them smaller
- write a Dockerfile that is small, fast and safe, for several processors at once
- say of each running program from which commit it comes
- explain reproducible builds, SBOM, checksums and signatures, and use them
- publish a release with one Git tag

## Prerequisites

- [Packages and modules](/programming/go/13-packages-and-modules/), [Code tools](/programming/go/18-code-tools/)
- [cgo](/programming/go/39-cgo-and-unsafe/): why static
- Docker for the container part
- Three tools for the last sections. This builds them, which takes a few minutes and more than 1 GB of disk space for the cache:

  ```bash norun
  go install github.com/google/ko@latest
  go install github.com/goreleaser/goreleaser/v2@latest
  go install github.com/sigstore/cosign/v3/cmd/cosign@latest
  export PATH="$PATH:$(go env GOPATH)/bin"
  command -v ko goreleaser cosign
  ```

  The last line must show three paths. If one is missing, the examples stay silent, because they send the error messages away. If you don't want to build them: each project also has finished files on its release page.

## Mental model

```mermaid
flowchart LR
  T["git tag v1.4.0"] --> C["test, vet, govulncheck"] --> B["build: 6 systems, reproducible"]
  B --> A["archives and checksums"] --> S["sign"] --> R["release page"]
  B --> I["container image, for 2 processors"] --> S
```

**Build once, carry the same thing everywhere.** What was tested is what runs, bit for bit. Don't build again for production.

## In depth

### Make it smaller

```bash
cd ~/code/coffee
size() { printf '%-28s %5.1f MB\n' "$1" $(stat -c %s $2 | awk '{print $1/1e6}'); }
export CGO_ENABLED=0
go build -o a . && size "normal" a
go build -trimpath -ldflags="-s -w" -o b . && size "-s -w -trimpath" b
gzip -9 -k -c b > b.gz && size "compressed, as in an image" b.gz
```

```text title="Example run"
normal                         9.5 MB
-s -w -trimpath                6.4 MB
compressed, as in an image     2.7 MB
```

- **`-s -w`** leaves out the table of symbols and the information for debuggers. Stack traces at a panic still work! But [`dlv`](/programming/go/19-debugging/) no longer does.
- **`-trimpath`** removes the paths of your computer (`/home/lena/projects/secret-customer/...`) from the file.

- **`GOAMD64=v3`** lets the compiler use newer instructions of the processor. The program is a bit faster and no longer starts on old machines: `This program can only be run on AMD64 processors with v3 microarchitecture support.` The default, `v1`, runs everywhere.
- **Tools like `upx`** compress the program further. Don't: it starts more slowly, needs more memory, and virus scanners sound the alarm.

What makes a program large? Usually one dependency. `go tool nm -size -sort size a | head`, or the tool `gsa` shows it.

### A container of a few megabytes

```bash
cd ~/code/coffee
cat > Dockerfile <<'END'
# Stage 1: build. Runs on your own processor, even if the result is for another one.
FROM --platform=$BUILDPLATFORM golang:1.27 AS build
WORKDIR /src

# First only the list of modules: this layer stays valid as long as it doesn't change.
COPY go.mod go.sum* ./
RUN go mod download

COPY . .
ARG TARGETOS TARGETARCH VERSION=dev
RUN --mount=type=cache,target=/root/.cache/go-build \
    CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH \
    go build -trimpath -ldflags="-s -w -X main.version=$VERSION" -o /out/coffee .

# Stage 2: run. No shell, no package manager, no root.
FROM gcr.io/distroless/static-debian13:nonroot
COPY --from=build /out/coffee /coffee
EXPOSE 8080
HEALTHCHECK --interval=10s CMD ["/coffee", "health"]
ENTRYPOINT ["/coffee"]
END
printf 'coffee-*\na\nb\nb.gz\n.git\n' > .dockerignore
docker build -q --build-arg VERSION=v1.4.0 -t coffee:v1.4.0 . > /dev/null
docker run --rm coffee:v1.4.0 version
docker image inspect coffee:v1.4.0 --format 'user {{.Config.User}}, start {{.Config.Entrypoint}}'
docker save coffee:v1.4.0 | gzip | wc -c | awk '{printf "to download: %.1f MB\n", $1/1e6}'
```

```text title="Example run"
coffee v1.4.0 (commit unknown, go1.27.5, linux/amd64)
user 65532, start [/coffee]
to download: 3.6 MB
```

Line by line, what each one is for:

| Line | Reason |
| --- | --- |
| two times `FROM` | the first image is thrown away, only `COPY --from=build` comes along |
| `go.mod` before the rest | if only your code changes, the modules aren't downloaded again |
| `--mount=type=cache` | Go's build cache survives between two builds: seconds instead of minutes. It's there only while **this** `RUN` line works, and it's never in the image. So every `RUN` that needs it must name it again. A second one with `target=/go/pkg/mod` keeps the downloaded modules. On a fresh CI machine, both are empty |
| `$BUILDPLATFORM`, `$TARGETARCH` | for ARM, your fast processor cross compiles, instead of emulating a slow one |
| `-X main.version=...` | sets a string variable while linking |
| `nonroot` | the process runs as user 65532. If somebody breaks in, they aren't root |
| `ENTRYPOINT [...]` with brackets | without a shell in between. There is none in here, and a shell often doesn't pass `SIGTERM` on |

**`-X` is a silent one.** It only sets a variable of the type `string`, at the top level of a package, and without a calculated value. For a constant, a misspelt name or a wrong path, **nothing happens, and nobody says so**. For another package than `main`, write its whole path: `-X example.com/coffee/version.Number=1.4.0`. So look at the result: `./coffee version`.

**Why is the second build so fast?** Go stores the result of each package, under a check sum of everything that went into it: source, options, compiler. If nothing has changed, it takes the stored one. A changed package is compiled anew, also those that import it. In a pipeline, keep the two directories `go env GOCACHE GOMODCACHE` between the runs. As a key, take the system, the Go version and the check sum of `go.sum`, and allow an older one as a second choice. `actions/setup-go` does most of this for you (with the check sum of `go.mod`, and without the second choice).

**Which image underneath?**

| Base | Size | What is in it | When |
| --- | --- | --- | --- |
| `scratch` | 0 | nothing at all | you bring certificates and time zones yourself |
| `distroless/static` | 2 to 7 MB | certificates, time zones, user, `/tmp` | **the normal case** |
| `alpine` | 13 MB | plus a shell and `apk`, with musl instead of glibc | you need tools |
| `debian:stable-slim` | 120 MB | plus glibc and more | cgo |

Two traps with `scratch`: without certificates, every HTTPS call ends with `x509: certificate signed by unknown authority`. And `time.LoadLocation("Europe/Berlin")` finds nothing: `unknown time zone Europe/Berlin` (a cure for this: `import _ "time/tzdata"`).

**"But how do I look inside, without a shell?"** In Kubernetes: `kubectl debug -it POD --image=busybox --target=coffee`. A second container with tools joins the first one. The tools come when you need them, not before.

### In the container: memory and processors

- **Processors:** since Go 1.25, `GOMAXPROCS` respects the CPU limit of the container. ([More](/programming/go/35-scheduler/))
- **Memory:** the garbage collector doesn't know the limit. Set `GOMEMLIMIT` to about 90 percent of it. ([Why](/programming/go/37-garbage-collector/))

```yaml
resources:
  requests: { cpu: 100m, memory: 128Mi }
  limits: { memory: 128Mi }
env:
  - name: GOMEMLIMIT
    value: 115MiB
```

### Which version is running there?

Inside a Git repository, `go build` writes the commit into the program by itself. If there is a tag, it becomes the version:

```bash
cd ~/code/coffee
unset CGO_ENABLED
printf 'coffee-*\na\nb\nb.gz\ndist\ncoffee\n*.key\n' > .gitignore
git init -q . && git add . && git -c user.name=mira -c user.email=mira@example.com commit -qm 'first cup'
git tag v1.4.0
go build . && ./coffee version | sed -E 's/commit [0-9a-f]+/commit .../'
echo '// a quick change' >> main.go
go build . && ./coffee version | sed -E 's/commit [0-9a-f]+/commit .../'
git checkout -q main.go
```

```text
coffee v1.4.0 (commit ..., go1.27.5, linux/amd64)
coffee v1.4.0+dirty (commit ..., go1.27.5, linux/amd64)
```

`+dirty` says: there was something in the folder that isn't in Git. **Such a program must never be published.** Nobody could ever build it again.

In our Dockerfile, `.git` isn't copied in, so the version comes from outside, with `-X`. Always log it at the start, and offer it as a metric (`coffee_build_info{version="v1.4.0"} 1`). Then you can see in the graph when which version came.

### The same input, the same file

A build is **reproducible** if anybody gets exactly the same bytes from the same source. Then you don't have to trust the builder: just build again and compare. Go does this nearly by itself:

```bash
rm -rf ~/code/one ~/code/two
git clone -q ~/code/coffee ~/code/one && git clone -q ~/code/coffee ~/code/two
for d in one two; do
  cd ~/code/$d
  CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /tmp/coffee-$d .
done
sha256sum /tmp/coffee-one /tmp/coffee-two | cut -c1-16,65-
cmp /tmp/coffee-one /tmp/coffee-two && echo "every byte is the same"
```

```text title="Example run"
388d7c701a81d6df  /tmp/coffee-one
388d7c701a81d6df  /tmp/coffee-two
every byte is the same
```

Two folders, one result. The necessary things: exactly the same Go version (`GOTOOLCHAIN=go1.27.5 go build ...`; the lines `go` and `toolchain` in `go.mod` only say which version is the **oldest** allowed one), `-trimpath`, no cgo, and **no build date** in the program. (Take the time of the commit instead, if you need one.) The Go project itself builds all its releases in this way, and anybody can check them.

### What is in it?

An **SBOM** (software bill of materials) is the list of ingredients. In Go, every program carries it along already. (From Go code, `buildinfo.ReadFile(path)` from `debug/buildinfo` reads the same.)

```bash
mkdir -p ~/code/ingredients && cd ~/code/ingredients
go mod init example.com/ingredients
cat > main.go <<'END'
package main

import (
	"fmt"

	"golang.org/x/text/language"
)

func main() { fmt.Println(language.Parse("is-IS")) }
END
go get golang.org/x/text@v0.3.5
go build -o app .
echo "--- the ingredients"
go version -m app | grep -E 'dep|mod'
echo "--- known holes, only from the finished file"
govulncheck -mode=binary app | grep -E 'Vulnerability|Found in|Fixed in' | head -6
```

```text title="Example run"
go: creating new go.mod: module example.com/ingredients
go: added golang.org/x/text v0.3.5
--- the ingredients
	mod	example.com/ingredients	(devel)	
	dep	golang.org/x/text	v0.3.5	h1:i6eZZ+zk0SOf0xgBpEpPD18qWcJda6q1sxt3S0kzyUQ=
	build	-buildmode=exe
--- known holes, only from the finished file
Vulnerability #1: GO-2021-0113
    Found in: golang.org/x/text@v0.3.5
    Fixed in: golang.org/x/text@v0.3.7
```

`govulncheck -mode=binary` needs no source code. So you can check programs of others, years later. Tools like `syft` write the same list in the standard formats SPDX and CycloneDX, if a customer asks for them.

### Checksum and signature

- A **checksum** (`sha256sum`) shows that a file wasn't damaged on the way. But if an attacker can exchange the file, they can exchange the checksum beside it as well.
- A **signature** shows **who** it's from. Only the one with the private key can create it, and anybody with the public key can check it.

```bash
mkdir -p ~/code/sign && cd ~/code/sign # outside the repository: a private key must never get into Git
cp ~/code/coffee/coffee . && sha256sum coffee > checksums.txt
export COSIGN_PASSWORD=only-for-practising
cosign generate-key-pair 2> /dev/null
cosign sign-blob --yes --key cosign.key --use-signing-config=false --tlog-upload=false \
  --bundle checksums.bundle checksums.txt > /dev/null 2>&1
check() { cosign verify-blob --key cosign.pub --insecure-ignore-tlog=true \
  --bundle checksums.bundle checksums.txt 2>&1 | grep -oE 'Verified OK|invalid signature' | head -1; }
echo "signature: $(check)"
sha256sum -c checksums.txt
echo "--- an attacker exchanges the program and the checksum"
echo 'evil' >> coffee && sha256sum coffee > checksums.txt
sha256sum -c checksums.txt
echo "signature: $(check)"
```

```text title="Example run"
signature: Verified OK
coffee: OK
--- an attacker exchanges the program and the checksum
coffee: OK
signature: invalid signature
```

The checksum was fooled, the signature wasn't. It's enough to sign the **list** of checksums, then all files are covered.

**The options:**

| Option | Does |
| --- | --- |
| `sign-blob FILE` | signs any file (*blob*: just bytes), not an image |
| `--yes` | doesn't ask |
| `--key cosign.key` | with this private key. The password comes from `COSIGN_PASSWORD` |
| `--bundle FILE` | write the signature into this file, and read it from there when checking |
| `--use-signing-config=false`, `--tlog-upload=false`, `--insecure-ignore-tlog=true` | only for practising: no public log. Normally, Cosign enters each signature there |
| `verify-blob --key cosign.pub` | check with the public key |

**What do you publish?** The program, `checksums.txt`, `checksums.bundle`, and the public key `cosign.pub`. Put the public key in a different place too, for example on your website. Whoever can exchange everything on the release page would otherwise exchange the key as well. `cosign.key` never leaves your house.

**And who looks after the private key?** This is the hard part. In a pipeline, you do without it: **keyless signing**. GitHub confirms "this is the workflow `release.yml` in the repository so-and-so", Sigstore issues a certificate for ten minutes, and the signature goes into the public log. No key that could be stolen. The person checking doesn't ask "which key?", but "**which workflow in which repository** made this?".

### `ko`: images without a Dockerfile

For Go, there is an even shorter way. `ko` builds the program and puts it into an image, without Docker:

```bash
cd ~/code/coffee
echo 'defaultBaseImage: gcr.io/distroless/static-debian13:nonroot' > .ko.yaml
KO_DOCKER_REPO=ko.local ko build --bare . 2>&1 | grep -oE 'Building.*|Added tag.*'
docker run --rm ko.local:latest version | sed -E 's/commit [0-9a-f]+/commit .../'
```

```text title="Example run"
Building example.com/coffee for linux/amd64
Added tag latest
coffee v1.4.0+dirty (commit ..., go1.27.5, linux/amd64)
```

`+dirty`, because the new file `.ko.yaml` isn't in Git yet. We change that in the next section.

`ko` knows the good habits from above by itself: a tiny base without a shell (we have chosen ours in `.ko.yaml`), nonroot, `-trimpath`, SBOM. And with `ko resolve -f deploy.yaml`, it replaces `ko://example.com/coffee` in Kubernetes files by the finished image. Many controllers are released in this way.

## Worked example: a release with one tag

**Goal:** `git tag v1.5.0 && git push --tags`, and ten minutes later there is a release page with files for six systems, checksums and a signature.

**Step 1: describe what you want.** GoReleaser reads `.goreleaser.yaml`:

```bash
cd ~/code/coffee
cat > .goreleaser.yaml <<'END'
version: 2
builds:
  - env: [CGO_ENABLED=0]                    # main: ./cmd/coffee, if the program isn't in the top folder
    goos: [linux, darwin, windows]          # three systems ...
    goarch: [amd64, arm64]                  # ... times two processors: six programs
    flags: [-trimpath]
    ldflags: ["-s -w -X main.version={{ .Version }}"] # the version comes from the Git tag
    mod_timestamp: "{{ .CommitTimestamp }}" # reproducible
archives:
  - formats: [tar.gz]                       # how the files are packed
    format_overrides:
      - goos: windows
        formats: [zip]                      # Windows people like zip better
checksum:
  name_template: checksums.txt
changelog:
  filters:
    exclude: ["^docs:", "^test:"]           # these commits don't get into the list of changes
END
git add . && git -c user.name=mira -c user.email=mira@example.com commit -qm 'release: with goreleaser'
git tag v1.5.0
git remote add origin https://github.com/example/coffee.git # take your own
goreleaser check 2>&1 | grep -E 'validated|error' | sed 's/^ *• *//'
```

```text title="Example run"
1 configuration file(s) validated
```

**Step 2: rehearse.** `--snapshot` does everything except publishing, and `--clean` first empties the folder `dist` of the last time:

```bash
cd ~/code/coffee
goreleaser release --snapshot --clean > /tmp/release.log 2>&1 || tail -5 /tmp/release.log
cd dist && ls *.tar.gz *.zip checksums.txt
echo "---"
sha256sum -c checksums.txt | tail -2
```

```text title="Example run"
checksums.txt
coffee_1.5.0-SNAPSHOT-6a4987e_darwin_amd64.tar.gz
coffee_1.5.0-SNAPSHOT-6a4987e_darwin_arm64.tar.gz
coffee_1.5.0-SNAPSHOT-6a4987e_linux_amd64.tar.gz
coffee_1.5.0-SNAPSHOT-6a4987e_linux_arm64.tar.gz
coffee_1.5.0-SNAPSHOT-6a4987e_windows_amd64.zip
coffee_1.5.0-SNAPSHOT-6a4987e_windows_arm64.zip
---
coffee_1.5.0-SNAPSHOT-6a4987e_windows_amd64.zip: OK
coffee_1.5.0-SNAPSHOT-6a4987e_windows_arm64.zip: OK
```

**Step 3: the pipeline.**

```yaml title=".github/workflows/release.yml"
name: release
on:
  push:
    tags: ["v*"]
permissions:
  contents: write # create the release page
  id-token: write # for keyless signing
jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0 # all tags, for the list of changes
      - uses: actions/setup-go@v7
        with:
          go-version-file: go.mod
      - run: go vet ./... && go test -race ./...
      - run: go run golang.org/x/vuln/cmd/govulncheck@latest ./...
      - run: go run github.com/goreleaser/goreleaser/v2@v2.20.7 release --clean
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

**With a signature.** Two additions. In the workflow, before GoReleaser:

```yaml norun
      - uses: sigstore/cosign-installer@v4.1.4
```

And in `.goreleaser.yaml`:

```yaml norun
signs:
  - cmd: cosign
    artifacts: checksum                      # only the list, it covers all files
    signature: "${artifact}.sigstore.json"
    args: [sign-blob, --yes, "--bundle=${signature}", "${artifact}"]
```

**From now on, rehearse with `goreleaser release --snapshot --clean --skip=sign`.** `--snapshot` leaves out the publishing, but not the signing. So Cosign would want to sign on your laptop too, open the browser for a login, and write your email address into a public log, for ever.

No key anywhere: with `id-token: write`, GitHub confirms who is signing. Your customers check it like this, and here you see the question "which workflow in which repository?" again:

```bash norun
cosign verify-blob checksums.txt --bundle checksums.txt.sigstore.json \
  --certificate-identity https://github.com/example/coffee/.github/workflows/release.yml@refs/tags/v1.5.0 \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
sha256sum -c checksums.txt --ignore-missing
```

`--certificate-identity` is the workflow with its tag, `--certificate-oidc-issuer` says who confirmed that: GitHub. `--ignore-missing` skips the files that you haven't downloaded.

**Step 4: think about the attacker.** This workflow may write releases. So: only from tags, tags protected in the repository settings, foreign actions pinned to a commit and not to a tag, and no other secrets in this job.

## Demo lab: two processors, one name

Time: 20 minutes. Your laptop has x86, the new servers have ARM. One image name shall fit both.

1. Build for ARM, although you don't have one:

   ```bash
   cd ~/code/coffee
   for arch in amd64 arm64; do
     docker build -q --platform linux/$arch --build-arg VERSION=v1.5.0 -t coffee:$arch . > /dev/null
     docker image inspect coffee:$arch --format '{{.Os}}/{{.Architecture}}'
   done
   ```

   ```text title="Example run"
   linux/amd64
   linux/arm64
   ```

2. For real publishing, both go into one list (*manifest list*), and Docker or Kubernetes picks the right one:

   ```text
   docker buildx build --platform linux/amd64,linux/arm64 -t ghcr.io/YOUR-NAME/coffee:v1.5.0 --push .
   ```

3. Start it, look at the health check, and stop it. How long does the stop take?

   ```bash
   docker run -d --name coffee -p 127.0.0.1:18046:8080 --memory 64m -e GOMEMLIMIT=58MiB coffee:amd64 > /dev/null
   sleep 1; curl -s http://127.0.0.1:18046/
   docker exec coffee /coffee health && echo "healthy"
   docker exec coffee sh 2>&1 | grep -o 'exec: "sh": executable file not found' | head -1
   docker stop coffee > /dev/null
   docker logs coffee 2>&1 | cut -d' ' -f3-
   docker rm coffee > /dev/null
   ```

   ```text title="Example run"
   One latte, please.
   healthy
   exec: "sh": executable file not found
   start: coffee v1.5.0 (commit unknown, go1.27.5, linux/amd64)
   stopped cleanly
   ```

   "stopped cleanly" proves that `SIGTERM` arrives. If the stop takes exactly 10 seconds, it doesn't: Docker has then used `SIGKILL`.

4. Tidy up:

   ```bash
   docker rmi -f coffee:amd64 coffee:arm64 coffee:v1.4.0 ko.local:latest > /dev/null 2>&1; echo done
   ```

   ```text
   done
   ```

## Exercises

**Recall**

1. What do `GOOS` and `GOARCH` do?
2. Why two stages in the Dockerfile?
3. What does a signature show that a checksum doesn't?

**Apply**

4. Build one of your own programs for a Raspberry Pi (64 bit), and check with `file`.
5. Change the Dockerfile to `scratch`. What do you have to copy in so that HTTPS works?
6. Find out from a finished program (for example `kubectl` or `terraform`) with which Go version it was built.

**Troubleshoot**

7. `exec /coffee: exec format error`. What happened?
8. `docker stop` always takes 10 seconds. The program handles `SIGTERM`. Where do you look?
9. Two builds of the same commit have different checksums. Name three possible reasons.

**Design**

10. Tests ran green with the image `:latest`, in production something else is running. How do you prevent this?
11. Would you release a program with the state `+dirty` if it's urgent?
12. What must happen in your company when a hole in the Go standard library becomes known?

<details>
<summary>Solutions</summary>

1. They name the target system and the target processor for the compiler. It can build for all of them on any machine.
2. Building needs a gigabyte of tools, running needs one file. Only the last stage becomes the image.
3. Who made it. A checksum only shows that nothing has changed since the checksum was calculated.
4. `CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build .`, `file` says `ARM aarch64`.
5. `COPY --from=build /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/`. In addition `USER 65532`, and if needed, `import _ "time/tzdata"`.
6. `go version $(which kubectl)`, with `-m` also all modules.
7. The program was built for another processor, for example ARM on x86. Check the architecture of the image, use `--platform`.
8. A shell stands in between and doesn't pass the signal on: a start script that calls the program without `exec`, or `ENTRYPOINT` without brackets, for example `ENTRYPOINT /coffee | tee log`.
9. Different Go versions, no `-trimpath`, a build date with `-X`, cgo with another compiler, `+dirty`.
10. Always deploy by the digest (`coffee@sha256:...`) or at least by a tag that is never moved. The same image goes from test to production.
11. No. Commit it, tag it, two more minutes. Otherwise nobody knows at the next fault what is running there.
12. Know which programs are affected: `go version -m` or `govulncheck -mode=binary` over all images. Raise the version in `go.mod`, build, deploy. Since everything is compiled in, an update of the operating system does **not** help.

</details>

## Break-fix scenario

Time limit: 30 minutes. You need Docker. Run `bash ~/learn/labs/programming/go/46-releasing/break.sh`. It makes `~/code/broken46`. Run the check as it says.

**What Tom reports:** "The new image is huge. In the harbour, it doesn't start: `./shop: not found`, though the file is there! I once repaired this by hand, and then it ran, but stopping it takes ten seconds."

`check.sh` must report three times "ok". You don't have to change `main.go`.

<details>
<summary>Solution</summary>

1. `CGO_ENABLED=0` is missing. The program needs the loader of glibc, which doesn't exist in Alpine: "no such file".
2. The second stage copies the whole compiler, `/usr/local/go`. The program doesn't need it. Copy only `shop`.
3. The container starts `start.sh`, and this calls `./shop` without `exec`. So the shell is process 1, and `SIGTERM` ends there. Leave the script out: `ENTRYPOINT ["/app/shop"]` (with the path to which you copied it), or write `exec ./shop` in it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which variable names the target processor? Type it.
= GOARCH
! `GOOS` names the system.

? What does `-trimpath` remove?
- The tests
+ The paths of your computer from the file
- Unused functions
! Good for privacy and for reproducible builds.

? Which base image is the normal case for a Go service without cgo?
- `golang`
- `debian`
+ `distroless/static`
! Certificates, time zones, a normal user, nothing more.

? HTTPS fails in a `scratch` container with "certificate signed by unknown authority". What's missing?
+ The list of the certification authorities
- The Internet
- The user
! Copy `ca-certificates.crt`, or take distroless.

? What does `+dirty` in the version mean?
- The program has a virus
+ There were changes that are not in Git
- The tests failed
! Never publish it.

? Which command shows the modules in a finished program? Type it without the file name.
= go version -m
! The list of ingredients is always included.

? An attacker can exchange files on your release page. What protects the users?
- A checksum beside it
+ A signature
- A longer file name
! They'd simply exchange the checksum as well.

? What is it called when the same source always results in the same bytes? Type the word.
= reproducible
= reproducible build
= reproducible builds
! Then anybody can check your release.

? Why `ENTRYPOINT ["/coffee"]` with brackets?
- It looks nicer
+ So that no shell stands in between, and `SIGTERM` surely arrives
- Otherwise the port isn't open
! Otherwise a stop may take ten seconds.

? A hole in the Go standard library is fixed. What do you have to do?
- Update the operating system
+ Build all programs again with the new Go version
- Nothing
! Everything is compiled in.
```

## Common mistakes

- **Shipping the build image.** 1.3 GB, with compiler and source code.
- **`latest` in production.** Nobody knows what it is, and tomorrow it's something else.
- **No `.dockerignore`.** `.git`, secrets and test data go into the build, and every change destroys the cache.
- **Building again for each environment.** Build once, configure from outside.
- **`GOMEMLIMIT` forgotten.**

## In production

- **Renew regularly, even without a change.** A monthly build with the newest Go version closes holes you haven't heard of.
- **Admission control:** a cluster can demand that only signed images start (Kyverno, Sigstore policy controller).
- **Keep the old versions.** The fastest repair is going back to the last image.
- **Debug information:** if you use `-s -w`, keep an unstripped copy, for the day when you need `dlv`.

## The same idea in other languages

- **[Python](/programming/python/37-packaging/):** no single file. There, you ship a "wheel" or a container with an interpreter and all packages.
- **[Rust](/programming/rust/42-building-and-releasing/):** also one file, for a static one the target `x86_64-unknown-linux-musl`. Cross compiling needs a bit more preparation.
- **Everywhere:** the same questions: small, traceable, reproducible, signed.

## Oral questions

1. *How do you build a good container for a Go service?* Strong answer: two stages, order for the cache, static, distroless, nonroot, brackets, limits. ([Container](#a-container-of-a-few-megabytes))
2. *How do you find out what exactly runs in production?* Strong answer: build info, commit, `go version -m`, digest, metric, log. ([Versions](#which-version-is-running-there))
3. *What is a reproducible build good for?* Strong answer: checking without trust, same version, trimpath, no date, cgo. ([Same input](#the-same-input-the-same-file))
4. *Checksum, signature, SBOM: what does each protect against?* Strong answer: damage, forgery, unknown contents; keyless; which workflow. ([Checksum and signature](#checksum-and-signature))
5. *How does a release run from the tag to the customer?* Strong answer: tag, checks, build once, archives, sign, publish, rights of the workflow. ([Worked example](#worked-example-a-release-with-one-tag))

## Cheat sheet

| Task | Command |
| --- | --- |
| For another system | `CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build` |
| All targets | `go tool dist list` |
| Small, without paths | `go build -trimpath -ldflags="-s -w"` |
| Set a variable | `-ldflags="-X main.version=v1.4.0"` |
| What is in it? | `go version -m FILE` |
| Holes in a finished file | `govulncheck -mode=binary FILE` |
| Rehearse a release | `goreleaser release --snapshot --clean` |
| Image without Docker | `KO_DOCKER_REPO=... ko build .` |
| Sign an image | `cosign sign IMAGE@sha256:...` |
| Look into a container without a shell | `kubectl debug -it POD --image=busybox --target=NAME` |

## Primary sources

- [The Go blog: Perfectly reproducible, verified Go toolchains](https://go.dev/blog/rebuild)
- [Distroless images](https://github.com/GoogleContainerTools/distroless) and [Docker: multi-stage builds](https://docs.docker.com/build/building/multi-stage/)
- [GoReleaser](https://goreleaser.com/), [ko](https://ko.build/), [Sigstore](https://docs.sigstore.dev/)
- [SLSA](https://slsa.dev/): levels for a trustworthy build

```next
Þórdís has her file, for the Mac, signed. The harbour downloads four megabytes instead of 1300. And if somebody asks which version is running there, the program itself answers.
Meanwhile, Tom has moved all shops into a Kubernetes cluster. "Now somebody only has to keep an eye on it," he says and looks at you. You could type `kubectl get pods` every five minutes. Or you write a program that listens to the whole cluster and tells you only when something interesting happens.
/programming/go/47-kubernetes-client/ | The Kubernetes client
```
