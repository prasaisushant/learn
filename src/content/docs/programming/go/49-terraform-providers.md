---
title: Terraform providers
description: Teach Terraform a service of your own. How a provider works, schema, plan and state, create, read, update, delete, drift, import, acceptance tests and publishing.
sidebar:
  label: Terraform providers
  order: 49
---

*Tested with Go 1.27.5, Terraform 1.17.3, terraform-plugin-framework 1.19 and terraform-plugin-testing 1.16 on Linux (x86-64). Time: about 130 minutes with the exercises.*

```story
Each branch gets its beans from Jón: 8 kilos of "house" for the airport, 5 for the harbour. Tom enters that on a web page of the roastery, by hand. Last month, somebody clicked "cancel" on the wrong line. On Saturday at eleven, the airport had no coffee.
"The servers, the network, the DNS, all that is in our Terraform files," says Lena. "Everyone can read them, and each change goes through a review. Only the beans aren't."
"Terraform is for clouds," says Tom.
"Is it?" you ask.
```

```guess
? How does Terraform know how to create a machine at Amazon, a DNS entry at Cloudflare, or a repository at GitHub?
- All of that is built into the program `terraform`
+ It doesn't know. For each service, it starts a small separate program that knows
- It downloads instructions as YAML
! These programs are called **providers**. There are thousands of them, almost all written in Go, and almost all do the same: translate four questions into HTTP requests. Yours will have about 200 lines.
```

## The basics first

If you have never used Terraform: you write down in text files **what there should be**, and Terraform makes it so.

```text
resource "bluecup_subscription" "airport" {
  branch = "airport"
  beans  = "house"
  kilos  = 8
}
```

`terraform plan` shows what it would do, `terraform apply` does it. This sounds like the [controller](/programming/go/48-controllers/) from the last lesson, "wanted" and "is". But there is a third thing:

```cards
file | The files (.tf) | What there **should** be. You write it.
folder | The state | What Terraform made **last time**, with the IDs. A JSON file that Terraform writes.
cloud | Reality | What the service says **now**.
```

Why the state? Our file says "a subscription for the airport". The roastery only knows `sub-1`. Somewhere it must be written down that these two are the same thing. Without the state, Terraform would order again each time.

```scene
title What happens at "terraform plan"
f file 0,0 "file" "8 kilos"
s folder 0,1.3 "state" "sub-1, 8 kilos"
t gear 50,0.65 "terraform"
r cloud 100,0.65 "roastery" "sub-1, 5 kilos"
step First it asks for each thing in the state: what are you like now? | s>t "sub-1" blue; t>r "sub-1?" blue | hi r
step The answer is not what was written down. Somebody has changed it by hand. This is called drift. | r>t "5 kilos" red | hi t
step Then it compares the file with reality. | f>t "8 kilos" green | hi t
step The difference is the plan: change 5 to 8. Only "apply" does it. | t>r "8 kilos" green | hi r
```

The provider's part in this is small. Terraform asks it four things about each kind of resource: **create** it, **read** it, **update** it, **delete** it. Everything else, comparing, order, showing, state, is done by Terraform.

:::tip[First visit?]
Read up to "It works", and copy the code as it is. The interesting part is `Read`: there the most mistakes are made, and there they cost the most.
:::

:::note[Provider or module?]
A **module** is a folder with normal Terraform files, variables and outputs: "one shop = one database + one address + two rules". It puts together what exists already. If you only repeat the same ten lines, write a module. A **provider** is a program and teaches Terraform something new. You need it only if there's an API that nobody has connected yet.
:::

## Why this matters

In almost each company there is something that has an API but no provider: the internal system for rights, the old firewall, the ticket system. With a provider, it goes into the same files, the same review, the same pipeline as everything else. And whoever has written one can read the others: "forces replacement", "known after apply" and "inconsistent result" stop being magic words.

## Objectives

After this page you can:

- explain how Terraform and a provider talk to each other
- write a resource with create, read, update and delete, and a data source
- tell apart null, unknown and a value
- handle drift, replacement and import correctly
- test a provider with real Terraform runs, and publish it

## Prerequisites

- [HTTP clients](/programming/go/29-http-clients/) and [servers](/programming/go/30-http-servers/), [errors](/programming/go/11-errors/)
- [gRPC](/programming/go/31-grpc/) for understanding, you don't write any here
- The program `terraform`, or `tofu` (OpenTofu, the same protocol)

## Mental model

```mermaid
sequenceDiagram
  participant T as terraform
  participant P as your provider
  participant R as roastery
  T->>P: start the program, connect by gRPC
  T->>P: which words do you know? (schema)
  P-->>T: subscription: branch, beans, kilos
  T->>P: create {airport, house, 8}
  P->>R: POST /subscriptions
  R-->>P: 201, id sub-1
  P-->>T: new state {sub-1, airport, house, 8}
  T->>T: write the state
```

The provider remembers **nothing**. It gets everything it needs handed over, and gives everything back.

## In depth

### The other side: a roastery

First, we need something with an API. This is Jón's order service, in memory. You know everything in it from [HTTP servers](/programming/go/30-http-servers/):

```bash
mkdir -p ~/code/bluecup && cd ~/code/bluecup
go mod init example.com/terraform-provider-bluecup 2> /dev/null
go get github.com/hashicorp/terraform-plugin-framework@v1.19.0 \
  github.com/hashicorp/terraform-plugin-framework-validators@v0.19.0 \
  github.com/hashicorp/terraform-plugin-testing@v1.16.0 2> /dev/null
```

```go title="bluecup/roastery/roastery.go"
// Package roastery is Jón's order service: subscriptions for beans, by HTTP and JSON.
package roastery

import (
	"encoding/json"
	"fmt"
	"net/http"
	"sync"
)

type Subscription struct {
	ID     string `json:"id"`
	Branch string `json:"branch"`
	Beans  string `json:"beans"`
	Kilos  int64  `json:"kilos"`
}

// Prices per kilo, in cents.
var prices = map[string]int64{"house": 1900, "decaf": 2100, "volcano": 3400}

type Service struct {
	mu   sync.Mutex
	last int
	subs map[string]Subscription
}

// Handler returns the service. Every request needs the token.
func Handler(token string) http.Handler {
	s := &Service{subs: map[string]Subscription{}}
	mux := http.NewServeMux()
	mux.HandleFunc("POST /subscriptions", s.create)
	mux.HandleFunc("GET /subscriptions/{id}", s.get)
	mux.HandleFunc("PUT /subscriptions/{id}", s.put)
	mux.HandleFunc("DELETE /subscriptions/{id}", s.delete)
	mux.HandleFunc("GET /beans/{name}", func(w http.ResponseWriter, r *http.Request) {
		price, ok := prices[r.PathValue("name")]
		if !ok {
			http.Error(w, "we don't roast that", http.StatusNotFound)
			return
		}
		reply(w, http.StatusOK, map[string]any{"name": r.PathValue("name"), "cents_per_kilo": price})
	})
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer "+token {
			http.Error(w, "who are you?", http.StatusUnauthorized)
			return
		}
		mux.ServeHTTP(w, r)
	})
}

func reply(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	json.NewEncoder(w).Encode(v)
}

// read takes a subscription from the request and checks it.
func read(w http.ResponseWriter, r *http.Request) (sub Subscription, ok bool) {
	if err := json.NewDecoder(r.Body).Decode(&sub); err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return sub, false
	}
	if _, known := prices[sub.Beans]; !known {
		http.Error(w, fmt.Sprintf("we don't roast %q", sub.Beans), http.StatusUnprocessableEntity)
		return sub, false
	}
	return sub, true
}

func (s *Service) create(w http.ResponseWriter, r *http.Request) {
	sub, ok := read(w, r)
	if !ok {
		return
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	s.last++
	sub.ID = fmt.Sprint("sub-", s.last)
	s.subs[sub.ID] = sub
	reply(w, http.StatusCreated, sub)
}

func (s *Service) get(w http.ResponseWriter, r *http.Request) {
	s.mu.Lock()
	defer s.mu.Unlock()
	sub, ok := s.subs[r.PathValue("id")]
	if !ok {
		http.Error(w, "no such subscription", http.StatusNotFound)
		return
	}
	reply(w, http.StatusOK, sub)
}

func (s *Service) put(w http.ResponseWriter, r *http.Request) {
	sub, ok := read(w, r)
	if !ok {
		return
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	old, ok := s.subs[r.PathValue("id")]
	switch {
	case !ok:
		http.Error(w, "no such subscription", http.StatusNotFound)
	case sub.Branch != old.Branch:
		http.Error(w, "a subscription can't move to another branch", http.StatusUnprocessableEntity)
	default:
		sub.ID = old.ID
		s.subs[sub.ID] = sub
		reply(w, http.StatusOK, sub)
	}
}

func (s *Service) delete(w http.ResponseWriter, r *http.Request) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if _, ok := s.subs[r.PathValue("id")]; !ok {
		http.Error(w, "no such subscription", http.StatusNotFound)
		return
	}
	delete(s.subs, r.PathValue("id"))
	w.WriteHeader(http.StatusNoContent)
}
```

```go title="bluecup/cmd/roastery/main.go"
// Command roastery runs Jón's order service on this machine.
package main

import (
	"log"
	"net/http"

	"example.com/terraform-provider-bluecup/roastery"
)

func main() {
	log.Fatal(http.ListenAndServe("127.0.0.1:18490", roastery.Handler("secret-beans")))
}
```

Note one rule of this service: **a subscription can't move to another branch**. Such rules exist everywhere. A disk can grow but not shrink, a database can't change its region. We'll have to tell Terraform.

### A client that knows nothing about Terraform

```go title="bluecup/client/client.go"
// Package client talks to the roastery. It knows nothing about Terraform.
package client

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"strings"
	"time"
)

// ErrNotFound means that the thing doesn't exist (any more).
var ErrNotFound = errors.New("not found")

type Subscription struct {
	ID     string `json:"id,omitempty"`
	Branch string `json:"branch"`
	Beans  string `json:"beans"`
	Kilos  int64  `json:"kilos"`
}

type Beans struct {
	Name         string `json:"name"`
	CentsPerKilo int64  `json:"cents_per_kilo"`
}

type Client struct {
	URL, Token string
	HTTP       http.Client
}

func New(url, token string) *Client {
	return &Client{URL: strings.TrimSuffix(url, "/"), Token: token, HTTP: http.Client{Timeout: 10 * time.Second}}
}

// do sends in as JSON, if there is any, and reads the answer into out.
func (c *Client) do(ctx context.Context, method, path string, in, out any) error {
	var body io.Reader
	if in != nil {
		b, err := json.Marshal(in)
		if err != nil {
			return err
		}
		body = bytes.NewReader(b)
	}
	req, err := http.NewRequestWithContext(ctx, method, c.URL+path, body)
	if err != nil {
		return err
	}
	req.Header.Set("Authorization", "Bearer "+c.Token)
	resp, err := c.HTTP.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	switch {
	case resp.StatusCode == http.StatusNotFound:
		return fmt.Errorf("%s %s: %w", method, path, ErrNotFound)
	case resp.StatusCode >= 300:
		text, _ := io.ReadAll(io.LimitReader(resp.Body, 500))
		return fmt.Errorf("%s %s: %s: %s", method, path, resp.Status, strings.TrimSpace(string(text)))
	case out == nil:
		return nil
	}
	return json.NewDecoder(resp.Body).Decode(out)
}

func (c *Client) Create(ctx context.Context, s Subscription) (out Subscription, err error) {
	err = c.do(ctx, "POST", "/subscriptions", s, &out)
	return out, err
}

func (c *Client) Get(ctx context.Context, id string) (out Subscription, err error) {
	err = c.do(ctx, "GET", "/subscriptions/"+id, nil, &out)
	return out, err
}

func (c *Client) Update(ctx context.Context, s Subscription) (out Subscription, err error) {
	err = c.do(ctx, "PUT", "/subscriptions/"+s.ID, s, &out)
	return out, err
}

func (c *Client) Delete(ctx context.Context, id string) error {
	return c.do(ctx, "DELETE", "/subscriptions/"+id, nil, nil)
}

func (c *Client) Beans(ctx context.Context, name string) (out Beans, err error) {
	err = c.do(ctx, "GET", "/beans/"+name, nil, &out)
	return out, err
}
```

Before it goes on, a map. You'll write six files, and this is who calls whom:

```mermaid
flowchart LR
  T["terraform"] -->|"gRPC"| M["main.go: starts the server"]
  M --> P["provider/provider.go: address, token, list of all words"]
  P --> S["provider/subscription.go: create, read, update, delete"]
  P --> D["provider/beans.go: only read"]
  S --> C["client/client.go: HTTP"]
  D --> C
  C -->|"HTTP"| R["roastery/roastery.go: Jón's service"]
```

Separate this from the provider. The client can be tested alone and used in other programs. The most important line is `ErrNotFound`: you'll soon see why the provider must be able to tell "it doesn't exist" from "I can't reach it".

### The provider

```go title="bluecup/provider/provider.go"
// Package provider teaches Terraform the roastery.
package provider

import (
	"context"
	"os"

	"github.com/hashicorp/terraform-plugin-framework/datasource"
	"github.com/hashicorp/terraform-plugin-framework/path"
	"github.com/hashicorp/terraform-plugin-framework/provider"
	"github.com/hashicorp/terraform-plugin-framework/provider/schema"
	"github.com/hashicorp/terraform-plugin-framework/resource"
	"github.com/hashicorp/terraform-plugin-framework/types"

	"example.com/terraform-provider-bluecup/client"
)

type bluecup struct{ version string }

func New(version string) func() provider.Provider {
	return func() provider.Provider { return &bluecup{version} }
}

// settings is what may stand in the block provider "bluecup" { ... }.
type settings struct {
	URL   types.String `tfsdk:"url"`
	Token types.String `tfsdk:"token"`
}

func (p *bluecup) Metadata(_ context.Context, _ provider.MetadataRequest, resp *provider.MetadataResponse) {
	resp.TypeName = "bluecup"
	resp.Version = p.version
}

func (p *bluecup) Schema(_ context.Context, _ provider.SchemaRequest, resp *provider.SchemaResponse) {
	resp.Schema = schema.Schema{Attributes: map[string]schema.Attribute{
		"url":   schema.StringAttribute{Required: true, Description: "Address of the roastery."},
		"token": schema.StringAttribute{Optional: true, Sensitive: true, Description: "Or BLUECUP_TOKEN."},
	}}
}

func (p *bluecup) Configure(ctx context.Context, req provider.ConfigureRequest, resp *provider.ConfigureResponse) {
	var s settings
	resp.Diagnostics.Append(req.Config.Get(ctx, &s)...)
	if resp.Diagnostics.HasError() {
		return
	}
	if s.URL.IsUnknown() || s.Token.IsUnknown() { // for example the output of another resource
		resp.Diagnostics.AddError("Address or token not known yet",
			"They are needed for the plan already. Use fixed values, a variable or BLUECUP_TOKEN.")
		return
	}
	token := s.Token.ValueString()
	if token == "" {
		token = os.Getenv("BLUECUP_TOKEN")
	}
	if token == "" {
		resp.Diagnostics.AddAttributeError(path.Root("token"), "No token",
			"Set token in the provider block, or better the environment variable BLUECUP_TOKEN.")
		return
	}
	c := client.New(s.URL.ValueString(), token)
	resp.ResourceData, resp.DataSourceData = c, c // arrives in the Configure of each resource
}

func (p *bluecup) Resources(context.Context) []func() resource.Resource {
	return []func() resource.Resource{func() resource.Resource { return &subscription{} }}
}

func (p *bluecup) DataSources(context.Context) []func() datasource.DataSource {
	return []func() datasource.DataSource{func() datasource.DataSource { return &beans{} }}
}
```

- **`Metadata`, `Schema`, `Configure`** are called by Terraform, in this order. The schema is the grammar of your words. With it, Terraform checks the files before anything is sent.
- **`tfsdk:"url"`** is the struct tag, as with [JSON](/programming/go/28-files-and-json/).
- **`resp.Diagnostics`** instead of `error`: a list of errors and warnings with a title, a text, and the place in the file (`path.Root("token")`). Nothing stops by itself. After each step that can fail, you check `HasError()` and `return`.
- **`Sensitive: true`** hides the value in the output. **It still stands in the state in plain text**, if it belongs to a resource.

### Null, unknown, known

Why `types.String` and not simply `string`? Because a value in Terraform has three possibilities:

```go title="bluecup/cmd/values/main.go"
package main

import (
	"fmt"

	"github.com/hashicorp/terraform-plugin-framework/types"
)

func main() {
	for _, v := range []types.String{types.StringValue("house"), types.StringValue(""), types.StringNull(), types.StringUnknown()} {
		fmt.Printf("%-10s null=%-5t unknown=%-5t ValueString()=%q\n", v, v.IsNull(), v.IsUnknown(), v.ValueString())
	}
}
```

```bash
cd ~/code/bluecup && go mod tidy 2> /dev/null
go run ./cmd/values
```

```text
"house"    null=false unknown=false ValueString()="house"
""         null=false unknown=false ValueString()=""
<null>     null=true  unknown=false ValueString()=""
<unknown>  null=false unknown=true  ValueString()=""
```

| | In the file | Example |
| --- | --- | --- |
| **known** | the value stands there | `beans = "house"` |
| **null** | nothing stands there | the line is missing |
| **unknown** | it will be known only during the apply | `id = (known after apply)` |

Look at the last column: `ValueString()` gives `""` for three of the four. Whoever only looks at it can't tell "not given" from "empty", and it's worse with "unknown": the plan would then promise an empty string.

That's also why the fields of the model have the type `types.String` and not simply `string`. With a plain `string`, reading fails as soon as nothing or "not yet known" stands there: `Value Conversion Error: Received null value`. So an `id` as a `string` fails at every single create. (A pointer, `*string`, can at least hold "nothing", but not "unknown".)

Two more details. A `types.String` that nobody has filled is **null**, not unknown. And a **list** can be known while single values in it aren't yet. Reading it into a `[]string` then fails. In checks and plan modifiers, read into a `[]types.String` and look at each one.

### The resource

```go title="bluecup/provider/subscription.go"
package provider

import (
	"context"
	"errors"
	"fmt"

	"github.com/hashicorp/terraform-plugin-framework-validators/int64validator"
	"github.com/hashicorp/terraform-plugin-framework/path"
	"github.com/hashicorp/terraform-plugin-framework/resource"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/int64default"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/planmodifier"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/stringplanmodifier"
	"github.com/hashicorp/terraform-plugin-framework/schema/validator"
	"github.com/hashicorp/terraform-plugin-framework/types"

	"example.com/terraform-provider-bluecup/client"
)

// subscription is the resource bluecup_subscription.
type subscription struct{ client *client.Client }

// model is one subscription as Terraform sees it: in the file, in the plan and in the state.
type model struct {
	ID     types.String `tfsdk:"id"`
	Branch types.String `tfsdk:"branch"`
	Beans  types.String `tfsdk:"beans"`
	Kilos  types.Int64  `tfsdk:"kilos"`
}

func (m model) toAPI() client.Subscription {
	return client.Subscription{ID: m.ID.ValueString(), Branch: m.Branch.ValueString(),
		Beans: m.Beans.ValueString(), Kilos: m.Kilos.ValueInt64()}
}

func fromAPI(s client.Subscription) model {
	return model{types.StringValue(s.ID), types.StringValue(s.Branch), types.StringValue(s.Beans), types.Int64Value(s.Kilos)}
}

func (r *subscription) Metadata(_ context.Context, req resource.MetadataRequest, resp *resource.MetadataResponse) {
	resp.TypeName = req.ProviderTypeName + "_subscription"
}

func (r *subscription) Schema(_ context.Context, _ resource.SchemaRequest, resp *resource.SchemaResponse) {
	resp.Schema = schema.Schema{
		Description: "Beans that Jón brings every week.",
		Attributes: map[string]schema.Attribute{
			"id": schema.StringAttribute{
				Computed: true, // the roastery decides
				PlanModifiers: []planmodifier.String{
					stringplanmodifier.UseStateForUnknown(), // and then never changes it
				},
			},
			"branch": schema.StringAttribute{
				Required: true,
				PlanModifiers: []planmodifier.String{
					stringplanmodifier.RequiresReplace(), // can't be changed, only made anew
				},
			},
			"beans": schema.StringAttribute{Required: true},
			"kilos": schema.Int64Attribute{
				Optional: true, Computed: true, Default: int64default.StaticInt64(5),
				Validators: []validator.Int64{int64validator.Between(1, 100)},
			},
		},
	}
}

func (r *subscription) Configure(_ context.Context, req resource.ConfigureRequest, resp *resource.ConfigureResponse) {
	if req.ProviderData == nil {
		return // Terraform calls it once before the provider is ready
	}
	c, ok := req.ProviderData.(*client.Client)
	if !ok {
		resp.Diagnostics.AddError("Bug in the provider", fmt.Sprintf("got %T", req.ProviderData))
		return
	}
	r.client = c
}

func (r *subscription) Create(ctx context.Context, req resource.CreateRequest, resp *resource.CreateResponse) {
	var plan model
	resp.Diagnostics.Append(req.Plan.Get(ctx, &plan)...)
	if resp.Diagnostics.HasError() {
		return
	}
	s, err := r.client.Create(ctx, plan.toAPI())
	if err != nil {
		resp.Diagnostics.AddError("The subscription was not created", err.Error())
		return
	}
	resp.Diagnostics.Append(resp.State.Set(ctx, fromAPI(s))...)
}

func (r *subscription) Read(ctx context.Context, req resource.ReadRequest, resp *resource.ReadResponse) {
	var state model
	resp.Diagnostics.Append(req.State.Get(ctx, &state)...)
	if resp.Diagnostics.HasError() {
		return
	}
	s, err := r.client.Get(ctx, state.ID.ValueString())
	if errors.Is(err, client.ErrNotFound) {
		resp.State.RemoveResource(ctx) // somebody has cancelled it: Terraform will plan a new one
		return
	}
	if err != nil {
		resp.Diagnostics.AddError("The subscription can't be read", err.Error())
		return
	}
	resp.Diagnostics.Append(resp.State.Set(ctx, fromAPI(s))...)
}

func (r *subscription) Update(ctx context.Context, req resource.UpdateRequest, resp *resource.UpdateResponse) {
	var plan model
	resp.Diagnostics.Append(req.Plan.Get(ctx, &plan)...)
	if resp.Diagnostics.HasError() {
		return
	}
	s, err := r.client.Update(ctx, plan.toAPI())
	if err != nil {
		resp.Diagnostics.AddError("The subscription was not changed", err.Error())
		return
	}
	resp.Diagnostics.Append(resp.State.Set(ctx, fromAPI(s))...)
}

func (r *subscription) Delete(ctx context.Context, req resource.DeleteRequest, resp *resource.DeleteResponse) {
	var state model
	resp.Diagnostics.Append(req.State.Get(ctx, &state)...)
	if resp.Diagnostics.HasError() {
		return
	}
	err := r.client.Delete(ctx, state.ID.ValueString())
	if err != nil && !errors.Is(err, client.ErrNotFound) { // already gone is fine
		resp.Diagnostics.AddError("The subscription was not cancelled", err.Error())
	}
}

// ImportState takes over what exists already: only the ID is written, Read does the rest.
func (r *subscription) ImportState(ctx context.Context, req resource.ImportStateRequest, resp *resource.ImportStateResponse) {
	resource.ImportStatePassthroughID(ctx, path.Root("id"), req, resp)
}
```

Take it piece by piece.

**The schema** says for each attribute who may set it:

| | Who decides | Here |
| --- | --- | --- |
| `Required` | the user, always | `branch`, `beans` |
| `Optional` | the user, if they want | `token` in the provider |
| `Computed` | the service | `id` |
| `Optional` + `Computed` | the user, otherwise the service or a `Default` | `kilos` |

Not everything is a single text. A list of texts, and a list of whole objects:

```go norun
"tags": schema.ListAttribute{Optional: true, ElementType: types.StringType},
"address": schema.ListNestedAttribute{
	Required: true,
	NestedObject: schema.NestedAttributeObject{Attributes: map[string]schema.Attribute{
		"street": schema.StringAttribute{Required: true},
		"floor":  schema.Int64Attribute{Optional: true},
	}},
},
```

```go norun
type address struct {
	Street types.String `tfsdk:"street"`
	Floor  types.Int64  `tfsdk:"floor"`
}

// in the model:
Tags    types.List `tfsdk:"tags"`
Address []address  `tfsdk:"address"`
```

**Plan modifiers** correct the plan before the user sees it:

- `RequiresReplace`: if this changes, delete the old thing and make a new one. That's our rule of the roastery. In the plan, it says `# forces replacement`.
- `UseStateForUnknown`: "the ID is the same as before". Without it, `id = (known after apply)` stands in each plan with a change, and everything that depends on the ID gets a question mark too.

You can write both kinds of helpers yourself. A **validator** has a description and one method, and is silent if nothing is there to check:

```go norun
type even struct{}

func (even) Description(context.Context) string         { return "must be even" }
func (even) MarkdownDescription(context.Context) string { return "must be even" }
func (even) ValidateInt64(_ context.Context, req validator.Int64Request, resp *validator.Int64Response) {
	if req.ConfigValue.IsNull() || req.ConfigValue.IsUnknown() {
		return
	}
	if req.ConfigValue.ValueInt64()%2 != 0 {
		resp.Diagnostics.AddAttributeError(req.Path, "Odd number", "Beans come in bags of 2 kilos.")
	}
}
```

A **plan modifier** looks the same, only the method is called `PlanModifyString(ctx, req planmodifier.StringRequest, resp *planmodifier.StringResponse)`. It compares `req.StateValue` with `req.PlanValue`. If the difference doesn't matter, for example only capital letters, it sets `resp.PlanValue = req.StateValue`, and there is nothing to change.

**The four functions** all have the same shape: fetch from the request (`Plan` or `State`), ask the client, put the answer into `resp.State`. And there are three rules in them:

1. **Write down what the service answered**, not what you sent. If both differ, Terraform reports it as an error: `Provider produced inconsistent result after apply`. That's strict and good: otherwise there would be a difference at each plan, forever.
2. **`Read`: "not found" is not an error.** `RemoveResource` tells Terraform: gone. It then plans a new one. But **only** with a real 404! Whoever treats each error as "gone" has everything ordered twice after one short network failure.
3. **`Delete`: already gone is fine.** The goal has been reached. (Idempotent, as with the controller.)

**And what if `Create` goes wrong halfway?** Three cases that you should know:

- **State written, and an error reported:** Terraform remembers the thing and marks it as **tainted**. The next apply destroys it and makes a new one. So nothing is lost, and nothing is there twice. That's what you want if the thing exists but isn't usable.
- **No error, but also no state written:** Terraform complains, `Missing Resource State After Create`. The thing exists at the service, but nobody knows about it. The next apply orders a second one.
- **Created, but not visible yet.** Many large services answer 201, and a `GET` one second later says 404, because the message hasn't reached all their servers yet (*eventual consistency*). If `Read` sees that, it calls `RemoveResource`, and the thing gets ordered again. So `Create` waits at the end until a `GET` finds it, and accepts 404 for a limited time, say one minute. In `Read`, 404 still means "gone".

What if `Create` succeeds at the service, but the answer gets lost? Then there's a subscription that nobody knows. Good services accept a key for this case ([idempotency key](/programming/go/29-http-clients/)). Terraform alone can't solve it.

### A data source: only read

```go title="bluecup/provider/beans.go"
package provider

import (
	"context"

	"github.com/hashicorp/terraform-plugin-framework/datasource"
	"github.com/hashicorp/terraform-plugin-framework/datasource/schema"
	"github.com/hashicorp/terraform-plugin-framework/types"

	"example.com/terraform-provider-bluecup/client"
)

// beans is the data source bluecup_beans: it only reads.
type beans struct{ client *client.Client }

type beansModel struct {
	Name         types.String `tfsdk:"name"`
	CentsPerKilo types.Int64  `tfsdk:"cents_per_kilo"`
}

func (d *beans) Metadata(_ context.Context, req datasource.MetadataRequest, resp *datasource.MetadataResponse) {
	resp.TypeName = req.ProviderTypeName + "_beans"
}

func (d *beans) Schema(_ context.Context, _ datasource.SchemaRequest, resp *datasource.SchemaResponse) {
	resp.Schema = schema.Schema{Attributes: map[string]schema.Attribute{
		"name":           schema.StringAttribute{Required: true},
		"cents_per_kilo": schema.Int64Attribute{Computed: true},
	}}
}

func (d *beans) Configure(_ context.Context, req datasource.ConfigureRequest, _ *datasource.ConfigureResponse) {
	if c, ok := req.ProviderData.(*client.Client); ok {
		d.client = c
	}
}

func (d *beans) Read(ctx context.Context, req datasource.ReadRequest, resp *datasource.ReadResponse) {
	var m beansModel
	resp.Diagnostics.Append(req.Config.Get(ctx, &m)...)
	if resp.Diagnostics.HasError() {
		return
	}
	b, err := d.client.Beans(ctx, m.Name.ValueString())
	if err != nil {
		resp.Diagnostics.AddError("No price for "+m.Name.ValueString(), err.Error())
		return
	}
	m.CentsPerKilo = types.Int64Value(b.CentsPerKilo)
	resp.Diagnostics.Append(resp.State.Set(ctx, m)...)
}
```

Same shape, but only `Read`, and the question comes from `req.Config`. There is no state to compare: it's asked anew at each plan.

### The main program

```go title="bluecup/main.go"
// Terraform starts this program itself and talks to it over gRPC.
package main

import (
	"context"
	"log"

	"github.com/hashicorp/terraform-plugin-framework/providerserver"

	"example.com/terraform-provider-bluecup/provider"
)

var version = "dev"

func main() {
	err := providerserver.Serve(context.Background(), provider.New(version),
		providerserver.ServeOpts{Address: "registry.terraform.io/bluecup/bluecup"})
	if err != nil {
		log.Fatal(err)
	}
}
```

```bash
cd ~/code/bluecup
go mod tidy 2> /dev/null
go vet ./... && go build -o terraform-provider-bluecup . && go build -o roast ./cmd/roastery
./terraform-provider-bluecup
```

```text title="Example run"
This binary is a plugin. These are not meant to be executed directly.
Please execute the program that consumes these plugins, which will
load any plugins automatically
```

It's an ordinary program with an unordinary caller. Terraform starts it with a secret word in the environment (`TF_PLUGIN_MAGIC_COOKIE`), the provider prints an address on `stdout`, and then the two speak [gRPC](/programming/go/31-grpc/). That's why **a provider must never print to `stdout`**. For messages, there's the package `tflog`, visible with `TF_LOG=DEBUG`.

A crash of the provider doesn't tear Terraform down with it. That is the reason for two processes, and it's the usual way of building plugins in Go.

### It works

Terraform normally fetches providers from a registry. For developing, you tell it: "this one is here on the disk". This is called **dev override**:

```bash
mkdir -p ~/code/shop && cd ~/code/shop
cat > dev.tfrc <<END
provider_installation {
  dev_overrides { "bluecup/bluecup" = "$HOME/code/bluecup" }
  direct {}
}
END
cat > main.tf <<'END'
# Which providers do we need? The left name is ours, "source" is the address in the registry.
terraform {
  required_providers {
    bluecup = { source = "bluecup/bluecup" }
  }
}

# The settings of the provider.
provider "bluecup" {
  url = "http://127.0.0.1:18490"
}

# data: only read something that exists already. Type "bluecup_beans", and "house" is our name for it.
data "bluecup_beans" "house" {
  name = "house"
}

# resource: this shall exist. The reference data.TYPE.NAME.FIELD also sets the order: first read, then create.
resource "bluecup_subscription" "airport" {
  branch = "airport"
  beans  = data.bluecup_beans.house.name
  kilos  = 8
}

# output: a value that is shown at the end.
output "euros_per_week" {
  value = data.bluecup_beans.house.cents_per_kilo * bluecup_subscription.airport.kilos / 100
}
END
cat > env.sh <<'END'
export TF_CLI_CONFIG_FILE=~/code/shop/dev.tfrc BLUECUP_TOKEN=secret-beans
END
```

Start the roastery (in reality in a second terminal: `~/code/bluecup/roast`), then plan and apply. With a dev override, `terraform init` isn't needed. (`direct {}` in `dev.tfrc` means: fetch all others as usual. `-auto-approve` in the commands doesn't ask "yes?" at `apply`. Only for practising.)

```bash
cd ~/code/shop && source env.sh
~/code/bluecup/roast & p=$!
sleep 1
terraform plan -no-color | sed -n '/^  # /,/^  + eur/p'
echo "=== apply"
terraform apply -auto-approve -no-color | sed -n '/Creating/,$p'
echo "=== once more"
terraform plan -no-color | grep '^No changes'
echo "=== what the roastery says"
curl -s -H 'Authorization: Bearer secret-beans' localhost:18490/subscriptions/sub-1
kill $p
```

```text title="Example run"
  # bluecup_subscription.airport will be created
  + resource "bluecup_subscription" "airport" {
      + beans  = "house"
      + branch = "airport"
      + id     = (known after apply)
      + kilos  = 8
    }

Plan: 1 to add, 0 to change, 0 to destroy.

Changes to Outputs:
  + euros_per_week = 152
=== apply
bluecup_subscription.airport: Creating...
bluecup_subscription.airport: Creation complete after 0s [id=sub-1]

Apply complete! Resources: 1 added, 0 changed, 0 destroyed.

Outputs:

euros_per_week = 152
=== once more
No changes. Your infrastructure matches the configuration.
=== what the roastery says
{"id":"sub-1","branch":"airport","beans":"house","kilos":8}
```

**Terraform can order coffee.** With a plan, a review, and a price that is calculated from the answer of the service.

"No changes" at the second plan is the most important test of a provider. If something always appears there although nobody has changed anything, users lose their trust in the plan, and one day overlook the real change.

## Worked example: somebody clicks on the wrong line

Our roastery forgets everything when it ends, so all this happens in one go. Three stories: somebody changes the amount, somebody cancels, and Mira moves the subscription to another branch.

```bash
cd ~/code/shop && source env.sh
rm -f terraform.tfstate*
~/code/bluecup/roast & p=$!
sleep 1
roastery() { curl -s -H 'Authorization: Bearer secret-beans' "$@"; }
show() { terraform plan -no-color | sed -n '/^  # /,/^Plan/p' | grep -E '#|->|Plan'; }
terraform apply -auto-approve -no-color > /dev/null

echo "=== somebody sets 5 kilos on the web page"
roastery -X PUT -d '{"branch":"airport","beans":"house","kilos":5}' localhost:18490/subscriptions/sub-1
show
terraform apply -auto-approve -no-color | grep Apply

echo "=== somebody cancels"
roastery -X DELETE localhost:18490/subscriptions/sub-1
show
terraform apply -auto-approve -no-color | grep Apply

echo "=== in the file, airport becomes harbour"
sed -i 's/branch = "airport"/branch = "harbour"/' main.tf
show
terraform apply -auto-approve -no-color | grep Apply

echo "=== 500 kilos by mistake"
sed 's/kilos  = 8/kilos  = 500/' main.tf > /tmp/main.tf.500 && cp main.tf /tmp/main.tf.good && cp /tmp/main.tf.500 main.tf
terraform plan -no-color 2>&1 | grep Attribute
cp /tmp/main.tf.good main.tf
kill $p
```

```text title="Example run"
=== somebody sets 5 kilos on the web page
{"id":"sub-1","branch":"airport","beans":"house","kilos":5}
  # bluecup_subscription.airport will be updated in-place
      ~ kilos  = 5 -> 8
        # (2 unchanged attributes hidden)
Plan: 0 to add, 1 to change, 0 to destroy.
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
=== somebody cancels
  # bluecup_subscription.airport will be created
Plan: 1 to add, 0 to change, 0 to destroy.
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
=== in the file, airport becomes harbour
  # bluecup_subscription.airport must be replaced
      ~ branch = "airport" -> "harbour" # forces replacement
      ~ id     = "sub-2" -> (known after apply)
        # (2 unchanged attributes hidden)
Plan: 1 to add, 0 to change, 1 to destroy.
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
=== 500 kilos by mistake
Error: Invalid Attribute Value
Attribute kilos value must be between 1 and 100, got: 500
```

In a full plan, there is a sign in front of each resource: `~` change, `+` create, `-` delete, `-/+` delete and create anew. Whenever you see `-/+` or `forces replacement` for a database, take your hands off the keyboard and read again.

(To protect against it: `lifecycle { prevent_destroy = true }`, or `create_before_destroy` if a gap would hurt.)

### What stands in the state

```bash
cd ~/code/shop
python3 - <<'END'
import json
s = json.load(open('terraform.tfstate'))
print('serial', s['serial'])
for r in s['resources']:
    print(r['mode'], r['type'] + '.' + r['name'], r['instances'][0]['attributes'])
END
```

```text title="Example run"
serial 6
data bluecup_beans.house {'cents_per_kilo': 1900, 'name': 'house'}
managed bluecup_subscription.airport {'beans': 'house', 'branch': 'harbour', 'id': 'sub-3', 'kilos': 8}
```

`serial` counts how often the state was written. `managed` is something that Terraform made, `data` something that it only read. And `instances` is a list, because one block can stand for several things (`count = 3`).

Plain JSON. So three rules for the operation: the state belongs in a shared place **with a lock** (otherwise two people order at the same time), it's **secret** (passwords of resources stand in it readable), and nobody edits it by hand. For values that should never get into it, newer Terraform versions have **write-only** attributes (`WriteOnly: true`) and **ephemeral** resources. A write-only value stands neither in the plan nor in the state, there it is null. So the provider must read it from `req.Config`. And Terraform can't notice that it has changed. That's why there is usually a normal number beside it, `password_wo_version`, and whoever changes the password raises the number.

## Demo lab: take over what exists

Time: 20 minutes. The harbour has had a subscription for years, ordered by hand. It should come under Terraform **without** being cancelled.

1. Start the roastery and order by hand, as Tom did:

   ```bash
   mkdir -p ~/code/takeover && cd ~/code/takeover && source ../shop/env.sh
   (~/code/bluecup/roast > /dev/null 2>&1 & echo $! > roast.pid)
   sleep 1
   curl -s -H 'Authorization: Bearer secret-beans' -d '{"branch":"harbour","beans":"decaf","kilos":3}' localhost:18490/subscriptions
   ```

   ```text
   {"id":"sub-1","branch":"harbour","beans":"decaf","kilos":3}
   ```

2. Say in the file what belongs together, with an `import` block, and describe the subscription. We deliberately make a mistake with the amount:

   ```bash
   cd ~/code/takeover && source ../shop/env.sh
   sed -n '1,/^}/p' ../shop/main.tf > main.tf
   cat >> main.tf <<'END'

   provider "bluecup" {
     url = "http://127.0.0.1:18490"
   }

   import {
     to = bluecup_subscription.harbour
     id = "sub-1"
   }

   resource "bluecup_subscription" "harbour" {
     branch = "harbour"
     beans  = "decaf"
     kilos  = 4
   }
   END
   terraform plan -no-color | sed -n '/^  # /,/^Plan/p'
   ```

   ```text title="Example run"
     # bluecup_subscription.harbour will be updated in-place
     # (imported from "sub-1")
     ~ resource "bluecup_subscription" "harbour" {
           beans  = "decaf"
           branch = "harbour"
           id     = "sub-1"
         ~ kilos  = 3 -> 4
       }

   Plan: 1 to import, 0 to add, 1 to change, 0 to destroy.
   ```

3. The plan shows how the file and reality differ. Correct the **file** (3 kilos), until nothing but the import is left. Only then apply:

   ```bash
   cd ~/code/takeover && source ../shop/env.sh
   sed -i 's/kilos  = 4/kilos  = 3/' main.tf
   terraform plan -no-color | grep ^Plan
   terraform apply -auto-approve -no-color | grep Apply
   terraform plan -no-color | grep '^No changes'
   kill $(cat roast.pid)
   ```

   ```text title="Example run"
   Plan: 1 to import, 0 to add, 0 to change, 0 to destroy.
   Apply complete! Resources: 1 imported, 0 added, 0 changed, 0 destroyed.
   No changes. Your infrastructure matches the configuration.
   ```

`ImportState` in our provider only writes the ID into the state. Everything else is then done by `Read`. If your `Read` leaves out a field, you'd notice it here.

**If one number isn't enough.** Some services find a thing only by two parts, for example zone and name. Then the user writes `harbour/latte`, and you take it apart:

```go norun
func (r *drink) ImportState(ctx context.Context, req resource.ImportStateRequest, resp *resource.ImportStateResponse) {
	zone, name, ok := strings.Cut(req.ID, "/")
	if !ok || zone == "" || name == "" {
		resp.Diagnostics.AddError("Wrong ID", fmt.Sprintf("want ZONE/NAME, got %q", req.ID))
		return
	}
	resp.Diagnostics.Append(resp.State.SetAttribute(ctx, path.Root("zone"), zone)...)
	resp.Diagnostics.Append(resp.State.SetAttribute(ctx, path.Root("name"), name)...)
}
```

`Read` runs right after this and must be able to find the thing with these two.

## Test with real Terraform runs

The package `terraform-plugin-testing` starts the real program `terraform`, with your provider inside the test. These are called **acceptance tests**. Since they often cost real money at real clouds, they only run with `TF_ACC=1`. We have it better: our roastery runs in the test too.

```go title="bluecup/provider/provider_test.go"
package provider

import (
	"fmt"
	"net/http/httptest"
	"regexp"
	"testing"

	"github.com/hashicorp/terraform-plugin-framework/providerserver"
	"github.com/hashicorp/terraform-plugin-go/tfprotov6"
	"github.com/hashicorp/terraform-plugin-testing/helper/resource"
	"github.com/hashicorp/terraform-plugin-testing/plancheck"

	"example.com/terraform-provider-bluecup/client"
	"example.com/terraform-provider-bluecup/roastery"
)

var factories = map[string]func() (tfprotov6.ProviderServer, error){
	"bluecup": providerserver.NewProtocol6WithError(New("test")()),
}

func TestAccSubscription(t *testing.T) {
	server := httptest.NewServer(roastery.Handler("t"))
	defer server.Close()
	jon := client.New(server.URL, "t") // the one who changes things by hand
	config := func(branch, more string) string {
		return fmt.Sprintf(`
			provider "bluecup" {
				url   = %q
				token = "t"
			}
			resource "bluecup_subscription" "it" {
				branch = %q
				beans  = "house"
				%s
			}`, server.URL, branch, more)
	}
	const it = "bluecup_subscription.it"
	planned := func(a plancheck.ResourceActionType) resource.ConfigPlanChecks {
		return resource.ConfigPlanChecks{PreApply: []plancheck.PlanCheck{plancheck.ExpectResourceAction(it, a)}}
	}

	resource.Test(t, resource.TestCase{
		ProtoV6ProviderFactories: factories,
		Steps: []resource.TestStep{
			{ // refused before anything is sent
				Config:      config("airport", "kilos = 500"),
				ExpectError: regexp.MustCompile("between 1 and 100"),
			},
			{ // create, with the default
				Config: config("airport", ""),
				Check: resource.ComposeAggregateTestCheckFunc(
					resource.TestCheckResourceAttr(it, "kilos", "5"),
					resource.TestCheckResourceAttr(it, "id", "sub-1")),
			},
			{ // change in place: the ID stays
				Config:           config("airport", "kilos = 8"),
				ConfigPlanChecks: planned(plancheck.ResourceActionUpdate),
				Check:            resource.TestCheckResourceAttr(it, "id", "sub-1"),
			},
			{ // take over what exists: must give the same as creating
				ResourceName: it, ImportState: true, ImportStateVerify: true,
			},
			{ // cancelled by hand: a new one is made
				PreConfig: func() {
					if err := jon.Delete(t.Context(), "sub-1"); err != nil {
						t.Fatal(err)
					}
				},
				Config:           config("airport", "kilos = 8"),
				ConfigPlanChecks: planned(plancheck.ResourceActionCreate),
				Check:            resource.TestCheckResourceAttr(it, "id", "sub-2"),
			},
			{ // another branch: away with the old one, make a new one
				Config:           config("harbour", "kilos = 8"),
				ConfigPlanChecks: planned(plancheck.ResourceActionDestroyBeforeCreate),
				Check:            resource.TestCheckResourceAttr(it, "id", "sub-3"),
			},
		},
	})
	if _, err := jon.Get(t.Context(), "sub-3"); err == nil {
		t.Error("sub-3 is still there after destroy")
	}
}
```

```bash
cd ~/code/bluecup && go mod tidy 2> /dev/null
TF_ACC=1 go test -v ./provider
```

```text title="Example run"
=== RUN   TestAccSubscription
--- PASS: TestAccSubscription (2.36s)
PASS
ok  	example.com/terraform-provider-bluecup/provider	2.366s
```

(`factories` is a table: "for the provider called `bluecup`, call this function". So the test runs our provider in its own process, without installing it, and Terraform talks to it by the same protocol, version 6.)

Each `TestStep` is one `apply` with a new file. After each step, the package does by itself what you'd forget: **a second plan, which must be empty**. And in the end, `destroy`. `ExpectResourceAction` checks not only the result but the way there: that `kilos` is changed in place, and that nobody loses their subscription for it.

**With a real cloud**, a test costs money, and it can leave things behind. The habits of the large providers:

- an account of its own, only for tests, with a limit on spending
- the key only for trusted branches, never for pull requests from strangers
- random names with a common beginning: `acctest.RandomWithPrefix("tf-test")`
- a job each night that deletes everything with this beginning that is older than a day (a **sweeper**), because broken test runs don't tidy up
- `-timeout 120m`, and not too many at the same time
- each night with all Terraform versions that you promise, not at every commit

## Publish it

The registry fetches providers from GitHub. The repository must be called `terraform-provider-NAME`, and the [release](/programming/go/46-releasing/) needs zip files for each platform, a list of check sums, and a signature with GPG. HashiCorp has a template with a finished GoReleaser file, `terraform-provider-scaffolding-framework`. The documentation is generated by `tfplugindocs` from the `Description` fields.

**The way in:** you log in to the registry with GitHub, choose the repository, and enter your **public** GPG key there. Each release also needs a small manifest file with the version of the protocol, the list `SHA256SUMS`, and its signature `SHA256SUMS.sig`. And what does the user's Terraform do? At the first `init`, it checks the signature with the key from the registry, then the check sum of the zip file, and writes it into `.terraform.lock.hcl`. From then on, only this file counts. Even the registry couldn't hand over something else.

For use inside a company, you need no public registry: many artifact stores can do it, or a directory with `filesystem_mirror`.

And versions count here twice: whoever renames an attribute breaks the files **and** the states of all users. For this, there's `Version` in the schema, with a `StateUpgrader` that translates old states. Suppose version 0 had `amount` instead of `kilos`:

```go norun
// Schema: Version: 1
func (r *subscription) UpgradeState(ctx context.Context) map[int64]resource.StateUpgrader {
	return map[int64]resource.StateUpgrader{
		0: { // from version 0 to the newest one
			PriorSchema: &oldSchema, // the schema as it was then
			StateUpgrader: func(ctx context.Context, req resource.UpgradeStateRequest, resp *resource.UpgradeStateResponse) {
				var old oldModel // with the field Amount
				resp.Diagnostics.Append(req.State.Get(ctx, &old)...)
				if resp.Diagnostics.HasError() {
					return
				}
				resp.Diagnostics.Append(resp.State.Set(ctx, model{old.ID, old.Branch, old.Beans, old.Amount})...)
			},
		},
	}
}
```

**A changed type needs this too.** If `kilos` was a text and becomes a number, the old state no longer fits, and the plan fails for everyone who has one. And keep all old entries: people skip versions. Each entry leads from **its** version directly to the newest, not to the next.

Test it like a customer: in the first step of an acceptance test, the **published** old version creates something (`ExternalProviders` with its version number). In the second step, your new code makes a plan, and it must be empty.

(Old providers are written with another library, `terraform-plugin-sdk/v2`. You don't have to change everything at once: `terraform-plugin-mux` puts both into one program, and you move one resource after the other, with the same test.)

## Controller or provider?

You can now write both. Which one when?

| | Controller (48) | Terraform provider |
| --- | --- | --- |
| Runs | always | only when somebody calls it |
| Drift | is put right in seconds | is shown at the next plan |
| Before a change | nobody asks | there is a plan to read |
| Memory | none, only the cluster | the state |
| Good for | what must stay alive by itself | what a person should decide: network, databases, contracts |

## Exercises

**Recall**

1. What are the three things that Terraform compares?
2. What must `Read` do when the thing no longer exists? And what if the service can't be reached?
3. What is the difference between null and unknown?

**Apply**

4. Add an optional attribute `note` to the subscription (roastery, client, provider), which can be changed in place.
5. Add a computed attribute `cents_per_week`. Think about what `UseStateForUnknown` would do here.
6. Write a check for `beans` that refuses capital letters already at the plan (`stringvalidator.RegexMatches`).

**Troubleshoot**

7. Each plan shows `~ tags = ["a", "b"] -> ["b", "a"]`, although nobody changes anything. What's the reason, and what do you do?
8. `Provider produced inconsistent result after apply: .beans: was "House", but now "house"`. Who is to blame?
9. After a network failure of one minute, Terraform wants to create 40 resources again that all still exist. Where is the fault?

**Design**

10. The service needs ten minutes for creating something. How do you build `Create`?
11. The roastery gives out an access key when creating, and never shows it again. What does that mean for `Read` and for the state?
12. A colleague wants a resource `bluecup_order` for a single delivery, once. Does this fit Terraform?

<details>
<summary>Solutions</summary>

1. Files, state, reality.
2. `resp.State.RemoveResource(ctx)`. If it can't be reached, report an error and leave the state as it is.
3. Null: nothing was given. Unknown: there will be a value, but only during the apply.
4. `Optional: true`, `types.String` in the model. Careful with `fromAPI`: if the service gives back `""` for "no note", you must turn it into `types.StringNull()`, otherwise you get "inconsistent result".
5. `Computed: true`, filled from the answer (or amount times price). `UseStateForUnknown` would be wrong: the value changes together with `kilos`, and the plan would promise the old one.
6. `Validators: []validator.String{stringvalidator.RegexMatches(regexp.MustCompile("^[a-z]+$"), "small letters only")}`.
7. The service gives back a list in a different order. If the order means nothing, use a set (`SetAttribute`) instead of a list.
8. The service changes the spelling, and the provider passes it on. Either refuse capital letters with a check, or compare without regard to case (a type with "semantic equality": if the content is the same, the text of the user stays in the state). For JSON, there is a finished one: `CustomType: jsontypes.NormalizedType{}` in the schema, and spaces or the order of the keys no longer matter.
9. In `Read`: every error is treated as "gone". Only a real 404 may lead to `RemoveResource`.
10. Start it, then ask at intervals until it's ready, with `ctx` and a time limit that the user can set (`terraform-plugin-framework-timeouts`). Write the ID into the state **early**, then it isn't lost if waiting fails.
11. `Read` can't fill the field, so it must keep the value from the state. The key stands in the state, so this is secret. Better: a write-only or ephemeral way, or the service puts the key into a secret store directly.
12. Rather not. Terraform describes things that **exist**, not events. What should `Read` say after the delivery, and what does `destroy` do? For such things, there are actions, or simply a script.

</details>

## Break-fix scenario

Time limit: 45 minutes. Run `bash ~/learn/labs/programming/go/49-terraform-providers/break.sh`. It makes `~/code/broken49`: the same provider, with four faults in **one** file. You need `terraform` in the `PATH`. Run `go mod tidy`, then the tests as it says.

**What Lena reports:** "If I change the kilos, Terraform calls it a bug in the provider. If somebody cancels by hand, no plan works any more. If somebody changes the amount by hand, Terraform says all is well. And moving to another branch gives an error 422."

<details>
<summary>Solution</summary>

All in `provider/subscription.go`:

1. `Update` writes the **old** state back. It must be the answer of the service: `resp.State.Set(ctx, fromAPI(s))`.
2. `Read` makes an error out of `ErrNotFound`. Before the general error: `if errors.Is(err, client.ErrNotFound) { resp.State.RemoveResource(ctx); return }`.
3. `Read` throws the answer away (`_, err :=`) and writes back what it was given. So drift stays invisible. Again `fromAPI(s)`.
4. `branch` lacks the plan modifier `stringplanmodifier.RequiresReplace()`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is a provider, technically?
- A library that is built into Terraform
+ A separate program that Terraform starts and talks to by gRPC
- A YAML file
! So it can be released separately, and its crash doesn't kill Terraform.

? Where does Terraform remember which real thing belongs to which block? Type the word.
= state
= the state
= state file
= terraform.tfstate
! With the IDs, in plain JSON.

? Somebody changes something by hand, past Terraform. What do you call the difference? Type the word.
= drift
! `Read` makes it visible.

? `Read` gets a 404. What do you do?
- Report an error
+ `resp.State.RemoveResource(ctx)`
- Create it again right there
! Terraform then plans the new creation itself.

? `Read` gets a timeout. What do you do?
+ Report an error
- `resp.State.RemoveResource(ctx)`
- Nothing, carry on as if all were well
! Otherwise everything is ordered a second time.

? Which plan modifier says "this can't be changed, make it anew"? Type the name.
= RequiresReplace
= RequiresReplace()
= stringplanmodifier.RequiresReplace()
! In the plan: "forces replacement".

? What does `(known after apply)` stand for?
- Null
- An error
+ An unknown value: the service decides on it during the apply
! `IsUnknown()` is true then.

? What do you write into the state after `Create`?
- What stood in the plan
+ What the service answered
- Only the ID
! If it doesn't fit the plan, Terraform says so.

? Which variable must be set for acceptance tests to run? Type its name.
= TF_ACC
= TF_ACC=1
! Because they can cost real money.

? You see `-/+` in the plan, in front of a database. What does it mean?
- It's being changed
+ It's being deleted and created anew
- Nothing is happening
! Read again, before you type yes.
```

## Common mistakes

- **Treating each error in `Read` as "gone".** The most expensive mistake there is in providers.
- **Never changing the state in `Read`.** Then drift is invisible and import useless.
- **`ValueString()` without a look at null and unknown.**
- **`UseStateForUnknown` on everything.** Only for what really never changes.
- **`fmt.Println` in the provider.** `stdout` belongs to the protocol.
- **Logic in the provider that belongs in the client.** Test the client without Terraform.

## In production

- **First look for an existing one.** Also think of the provider `http`, or a generator: HashiCorp has one (still a preview) that makes a frame from an OpenAPI description.
- **Limits of the service:** Terraform works on 10 resources at a time (`-parallelism`). If the service says 429, let the client [wait and repeat](/programming/go/29-http-clients/).
- **Pin the version** with `required_providers` and commit `.terraform.lock.hcl`: it holds the check sums. `~> 1.4` means "1.4 or newer, but below 2.0", and `~> 1.4.0` only "below 1.5.0": the **last** number may grow. The first `init` takes the newest that fits. After that, the version stands in the lock file, until somebody calls `terraform init -upgrade`. If a colleague with a Mac gets an error about them, the file only knows the sums for Linux. `terraform providers lock -platform=linux_amd64 -platform=darwin_arm64` adds the others.
- **Plan in the pull request, apply after the merge.** The people who review should see the plan, not only the file.

## The same idea in other languages

- **Python:** there is no usual way of writing a provider, but Pulumi, a relative of Terraform, lets you write the **files** in Python. Ansible modules are the closest relative: "state: present", with a comparison before each change.
- **Rust:** possible, since it's only gRPC, but there's no official package. In practice, providers are written in Go.
- **OpenTofu:** the free sibling of Terraform, with the same protocol. Your provider runs there without a change.

## Oral questions

1. *What happens at `terraform plan`?* Strong answer: start providers, schema, read each thing from the state, compare with the files, plan modifiers, show. ([The basics first](#the-basics-first))
2. *Why does Terraform need a state?* Strong answer: names to IDs, what to delete, dependencies, secret, lock. ([What stands in the state](#what-stands-in-the-state))
3. *Which rules apply to `Read`?* Strong answer: real 404 only, everything else an error, write all fields, basis for drift and import. ([The resource](#the-resource))
4. *What are null, unknown and known?* Strong answer: with an example each, consequences for the plan. ([Null, unknown, known](#null-unknown-known))
5. *When a controller, when a provider?* Strong answer: always running or on call, plan to read, state, what the thing is. ([Controller or provider?](#controller-or-provider))

## Cheat sheet

| Task | How |
| --- | --- |
| Start | `providerserver.Serve(ctx, provider.New(version), opts)` |
| Use it from the disk | `dev_overrides` in the file `TF_CLI_CONFIG_FILE` |
| Fetch | `req.Plan.Get(ctx, &m)`, `req.State.Get`, `req.Config.Get` |
| Write down | `resp.State.Set(ctx, m)` |
| Gone | `resp.State.RemoveResource(ctx)` |
| Error | `resp.Diagnostics.AddError("title", "text")`, then `return` |
| Must be made anew | `stringplanmodifier.RequiresReplace()` |
| Never changes | `stringplanmodifier.UseStateForUnknown()` |
| Default | `Optional` + `Computed` + `Default` |
| Take over | `import { to = ..., id = "..." }`, `ImportStatePassthroughID` |
| Test | `TF_ACC=1 go test ./provider` |
| What does it do? | `TF_LOG=DEBUG terraform plan` |

## Primary sources

- [Plugin framework](https://developer.hashicorp.com/terraform/plugin/framework)
- [Acceptance tests](https://developer.hashicorp.com/terraform/plugin/testing)
- [The template](https://github.com/hashicorp/terraform-provider-scaffolding-framework) and [how to publish](https://developer.hashicorp.com/terraform/registry/providers/publishing)
- [The plugin protocol](https://developer.hashicorp.com/terraform/plugin/terraform-plugin-protocol)

```next
The beans stand in a file, next to the DNS and the servers. When Tom wants to change the amount, he opens a pull request, and Mira writes "ok" below it. The web page of the roastery has not been opened for weeks.
You've written thousands of lines by now. But the programs that you use each day have hundreds of thousands, or millions, written by strangers. One day, something in there will go wrong, and the answer will stand only in the source. Where do you begin with two million lines?
/programming/go/50-reading-large-projects/ | Reading large projects
```
