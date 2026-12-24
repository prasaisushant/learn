#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken49"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken49

go 1.26.0
END
mkdir -p "$d/client"
cat > "$d/client/client.go" <<'END'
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
END
cat > "$d/go.mod" <<'END'
module example.com/broken49

go 1.26.0

require (
	github.com/hashicorp/terraform-plugin-framework v1.19.0
	github.com/hashicorp/terraform-plugin-framework-validators v0.19.0
	github.com/hashicorp/terraform-plugin-go v0.31.0
	github.com/hashicorp/terraform-plugin-testing v1.16.0
)

require (
	github.com/ProtonMail/go-crypto v1.4.1 // indirect
	github.com/agext/levenshtein v1.2.3 // indirect
	github.com/apparentlymart/go-textseg/v15 v15.0.0 // indirect
	github.com/cloudflare/circl v1.6.3 // indirect
	github.com/fatih/color v1.18.0 // indirect
	github.com/golang/protobuf v1.5.4 // indirect
	github.com/google/go-cmp v0.7.0 // indirect
	github.com/hashicorp/errwrap v1.1.0 // indirect
	github.com/hashicorp/go-checkpoint v0.5.0 // indirect
	github.com/hashicorp/go-cleanhttp v0.5.2 // indirect
	github.com/hashicorp/go-cty v1.5.0 // indirect
	github.com/hashicorp/go-hclog v1.6.3 // indirect
	github.com/hashicorp/go-multierror v1.1.1 // indirect
	github.com/hashicorp/go-plugin v1.7.0 // indirect
	github.com/hashicorp/go-retryablehttp v0.7.8 // indirect
	github.com/hashicorp/go-uuid v1.0.3 // indirect
	github.com/hashicorp/go-version v1.9.0 // indirect
	github.com/hashicorp/hc-install v0.9.4 // indirect
	github.com/hashicorp/hcl/v2 v2.24.0 // indirect
	github.com/hashicorp/logutils v1.0.0 // indirect
	github.com/hashicorp/terraform-exec v0.25.1 // indirect
	github.com/hashicorp/terraform-json v0.27.2 // indirect
	github.com/hashicorp/terraform-plugin-log v0.10.0 // indirect
	github.com/hashicorp/terraform-plugin-sdk/v2 v2.40.0 // indirect
	github.com/hashicorp/terraform-registry-address v0.4.0 // indirect
	github.com/hashicorp/terraform-svchost v0.2.1 // indirect
	github.com/hashicorp/yamux v0.1.2 // indirect
	github.com/mattn/go-colorable v0.1.14 // indirect
	github.com/mattn/go-isatty v0.0.20 // indirect
	github.com/mitchellh/copystructure v1.2.0 // indirect
	github.com/mitchellh/go-testing-interface v1.14.1 // indirect
	github.com/mitchellh/go-wordwrap v1.0.1 // indirect
	github.com/mitchellh/mapstructure v1.5.0 // indirect
	github.com/mitchellh/reflectwalk v1.0.2 // indirect
	github.com/oklog/run v1.2.0 // indirect
	github.com/vmihailenco/msgpack v4.0.4+incompatible // indirect
	github.com/vmihailenco/msgpack/v5 v5.4.1 // indirect
	github.com/vmihailenco/tagparser/v2 v2.0.0 // indirect
	github.com/zclconf/go-cty v1.18.1 // indirect
	golang.org/x/crypto v0.50.0 // indirect
	golang.org/x/mod v0.35.0 // indirect
	golang.org/x/net v0.52.0 // indirect
	golang.org/x/sync v0.20.0 // indirect
	golang.org/x/sys v0.43.0 // indirect
	golang.org/x/text v0.36.0 // indirect
	golang.org/x/tools v0.43.0 // indirect
	google.golang.org/appengine v1.6.8 // indirect
	google.golang.org/genproto/googleapis/rpc v0.0.0-20251202230838-ff82c1b0f217 // indirect
	google.golang.org/grpc v1.79.3 // indirect
	google.golang.org/protobuf v1.36.11 // indirect
)
END
mkdir -p "$d/provider"
cat > "$d/provider/beans.go" <<'END'
package provider

import (
	"context"

	"github.com/hashicorp/terraform-plugin-framework/datasource"
	"github.com/hashicorp/terraform-plugin-framework/datasource/schema"
	"github.com/hashicorp/terraform-plugin-framework/types"

	"example.com/broken49/client"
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
END
mkdir -p "$d/provider"
cat > "$d/provider/provider.go" <<'END'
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

	"example.com/broken49/client"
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
END
mkdir -p "$d/provider"
cat > "$d/provider/provider_test.go" <<'END'
package provider

import (
	"fmt"
	"net/http/httptest"
	"testing"

	"github.com/hashicorp/terraform-plugin-framework/providerserver"
	"github.com/hashicorp/terraform-plugin-go/tfprotov6"
	"github.com/hashicorp/terraform-plugin-testing/helper/resource"
	"github.com/hashicorp/terraform-plugin-testing/terraform"

	"example.com/broken49/client"
	"example.com/broken49/roastery"
)

const it = "bluecup_subscription.it"

// run creates a subscription with 8 kilos for the airport, then does step.
func run(t *testing.T, step func(jon *client.Client, config func(branch string, kilos int) string) resource.TestStep) {
	t.Helper()
	server := httptest.NewServer(roastery.Handler("t"))
	defer server.Close()
	config := func(branch string, kilos int) string {
		return fmt.Sprintf(`
			provider "bluecup" {
				url   = %q
				token = "t"
			}
			resource "bluecup_subscription" "it" {
				branch = %q
				beans  = "house"
				kilos  = %d
			}`, server.URL, branch, kilos)
	}
	resource.Test(t, resource.TestCase{
		ProtoV6ProviderFactories: map[string]func() (tfprotov6.ProviderServer, error){
			"bluecup": providerserver.NewProtocol6WithError(New("test")()),
		},
		Steps: []resource.TestStep{{Config: config("airport", 8)}, step(client.New(server.URL, "t"), config)},
	})
}

func TestAccMoreKilos(t *testing.T) {
	run(t, func(_ *client.Client, config func(string, int) string) resource.TestStep {
		return resource.TestStep{Config: config("airport", 12), Check: resource.TestCheckResourceAttr(it, "kilos", "12")}
	})
}

func TestAccCancelledByHand(t *testing.T) {
	run(t, func(jon *client.Client, config func(string, int) string) resource.TestStep {
		return resource.TestStep{
			PreConfig: func() { jon.Delete(t.Context(), "sub-1") },
			Config:    config("airport", 8), Check: resource.TestCheckResourceAttr(it, "id", "sub-2"),
		}
	})
}

func TestAccChangedByHand(t *testing.T) {
	run(t, func(jon *client.Client, config func(string, int) string) resource.TestStep {
		return resource.TestStep{
			PreConfig: func() {
				jon.Update(t.Context(), client.Subscription{ID: "sub-1", Branch: "airport", Beans: "house", Kilos: 99})
			},
			Config: config("airport", 8),
			Check: func(*terraform.State) error {
				if s, err := jon.Get(t.Context(), "sub-1"); err != nil || s.Kilos != 8 {
					return fmt.Errorf("the roastery still says %d kilos (%v), the file says 8", s.Kilos, err)
				}
				return nil
			},
		}
	})
}

func TestAccOtherBranch(t *testing.T) {
	run(t, func(_ *client.Client, config func(string, int) string) resource.TestStep {
		return resource.TestStep{Config: config("harbour", 8), Check: resource.TestCheckResourceAttr(it, "branch", "harbour")}
	})
}
END
mkdir -p "$d/provider"
cat > "$d/provider/subscription.go" <<'END'
package provider

import (
	"context"
	"errors"
	"fmt"

	"github.com/hashicorp/terraform-plugin-framework-validators/int64validator"
	"github.com/hashicorp/terraform-plugin-framework/resource"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/int64default"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/planmodifier"
	"github.com/hashicorp/terraform-plugin-framework/resource/schema/stringplanmodifier"
	"github.com/hashicorp/terraform-plugin-framework/schema/validator"
	"github.com/hashicorp/terraform-plugin-framework/types"

	"example.com/broken49/client"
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
	_, err := r.client.Get(ctx, state.ID.ValueString())
	if err != nil {
		resp.Diagnostics.AddError("The subscription can't be read", err.Error())
		return
	}
	resp.Diagnostics.Append(resp.State.Set(ctx, state)...)
}

func (r *subscription) Update(ctx context.Context, req resource.UpdateRequest, resp *resource.UpdateResponse) {
	var plan, state model
	resp.Diagnostics.Append(req.Plan.Get(ctx, &plan)...)
	resp.Diagnostics.Append(req.State.Get(ctx, &state)...)
	if resp.Diagnostics.HasError() {
		return
	}
	_, err := r.client.Update(ctx, plan.toAPI())
	if err != nil {
		resp.Diagnostics.AddError("The subscription was not changed", err.Error())
		return
	}
	resp.Diagnostics.Append(resp.State.Set(ctx, state)...)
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
END
mkdir -p "$d/roastery"
cat > "$d/roastery/roastery.go" <<'END'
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
END
echo "Broken. Go to $d and run: go mod tidy && TF_ACC=1 go test ./provider"
