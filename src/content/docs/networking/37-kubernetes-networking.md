---
title: Kubernetes networking
description: Pod addresses and CNI, Services and kube-proxy, cluster DNS, NodePort, LoadBalancer, Ingress and Gateway API, NetworkPolicy, and finding faults step by step.
sidebar:
  label: Kubernetes networking
  order: 37
---

*Tested on Ubuntu 26.04.1 LTS with k3s v1.37.4 (Kubernetes 1.37), one node, Flannel and kube-proxy in iptables mode.*

```story
You delete a running part of the shop. On purpose. In the middle of the day. Mira screams.
Three seconds later, a new one is there, on another server, with another address. No customer has noticed anything. "How do the others know where it lives now?" "They do not know it," you say. "They do not have to."
```

```guess
? You call a company and dial "Sales". Do you need to know which employee is working today?
- Yes, his name and his own number
+ No. The number of the department stays, and the people behind it change
! This one sentence is the whole secret of Kubernetes networks. The rest is how it is built.
```

## The basics first

### Who is who

**Kubernetes** is a program that spreads containers over many servers and takes care of them. If one dies, it starts a new one.

```cards
server | Node | One of the servers
box | Pod | The smallest unit: one container (sometimes a few that belong together) with **its own address**
person | Service | A fixed address and a fixed name for a group of pods. The "department"
router | Ingress, Gateway | The reception for visitors from outside
```

### Pods come and go, the Service stays

```scene
title The shop calls a name, and not a person
s box 0,0.8 "Shop" "pod"
v balancer 45,0.8 "Service database" "10.43.0.50, fixed" 
a box 95,0 "Pod A" "10.42.1.7"
b box 95,1.6 "Pod B" "10.42.2.9"
s -- v
v -- a
v -- b
step The shop asks for "database". The phone book of the cluster gives the address of the **Service**: 10.43.0.50. It never changes. | s>v "database, please" | hi v
step The Service has a list of the living pods. It chooses one of them. | v>a green | hi a
step Pod A dies. It disappears from the list. | | hi b
step The next question goes to pod B. The shop noticed nothing. | s>v>b "database, please" green | hi b
step A new pod with a **new** address appears. It joins the list by itself. | v>a green | hi a
```

Do you recognise it? It is a **load balancer** with a health check. Only that the list writes itself.

### Three simple rules

1. Every pod has its own address.
2. Every pod can reach every other pod, on whatever server, **without NAT**.
3. What you call is not the pod, but the Service.

How do packets get from one server to another? Often in a box: a tunnel, like in [the page about overlays](/networking/35-tunnels-and-overlays/). You see, all your knowledge comes back here.

### From outside to inside

```scene
title The way of a customer into the cluster
u person 0,0.5 "Customer"
g router 34,0.5 "Gateway" "reads the name"
s balancer 67,0.5 "Service" "shop"
p box 100,0.5 "Pod"
u -- g
g -- s
s -- p
step A customer opens shop.bluecup.example. | u>g "shop, please" | hi g
step The reception reads the name and knows the right department. | g>s "for: shop" orange | hi s
step The Service chooses a healthy pod. | s>p green | hi p
```

```guess
? The Service exists, the pods are running, and still you get no answer. The list of the Service is **empty**. What is a likely reason?
- The cable
+ The label on the pods does not fit to what the Service is looking for
! A Service finds its people by a **label**, for example `app=shop`. One typing mistake, and the department has no employees. Look at this list first: it saves you half an hour.
```

### Everybody may talk with everybody?

At the beginning, yes. This is practical and dangerous. With **network policies**, you write a list for the doorman between the pods: "Only the shop may talk to the database."

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Cloud networks](/networking/38-cloud-networking/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

In Kubernetes, containers come and go all the time. Every new one has a new address. A shop with 40 services would have to update its address book every minute. Kubernetes has an answer: a **Service**, a fixed name and a fixed address in front of changing containers.

If you ask people at work what is hard about Kubernetes, most say: "the network". But it consists only of parts from the last pages: namespaces, veth, bridges, VXLAN, DNAT and DNS. This page puts them together.

## Objectives

After this page you can:

- explain how a pod gets its address, and how pods on different nodes talk to each other
- explain what a Service really is
- choose between ClusterIP, NodePort, LoadBalancer and Ingress or Gateway
- write a NetworkPolicy
- find a fault in the right order: pod, endpoints, Service, DNS, policy, Ingress

## Prerequisites

- [Virtual machines and container networking](/networking/36-container-networking/)
- [Tunnels and overlay networks](/networking/35-tunnels-and-overlays/)
- [Load balancing](/networking/29-load-balancing/)

## Mental model

A **company with a telephone switchboard**.

- The **pods** are employees. They change often, and each new one gets a new extension number.
- The **Service** is the number of the department: "Sales: 100". Whoever dials it reaches one of the people who are there **today**.
- The **endpoints** are the list of who is on duty in Sales today.
- **DNS** is the telephone book: "Sales = 100".
- The **Ingress** or **Gateway** is the reception: visitors from the street are led to the right department.

```mermaid
flowchart LR
  client["Pod client<br/>10.42.0.9"] -->|"1: web = ?"| dns["CoreDNS<br/>10.43.0.10"]
  client -->|"2: to 10.43.192.154:80"| svc["Service web<br/>(only a rule)"]
  svc -->|"DNAT"| p1["Pod web<br/>10.42.0.7:8080"]
  svc -->|"DNAT"| p2["Pod web<br/>10.42.0.8:8080"]
```

## In depth

### Install a small cluster

For practice, **k3s** is enough: a complete Kubernetes in one program.

```text
curl -sfL https://get.k3s.io | sudo sh -
sudo k3s kubectl get nodes
```

The first line loads the installation script and runs it as root. Look at such scripts before you use them. The second one must show your computer with `Ready`, after a minute. Remove everything later: `sudo /usr/local/bin/k3s-uninstall.sh`.

`kubectl` is the command line. In the examples, we write only `kubectl`; with k3s, type `sudo k3s kubectl`. `-n shop` = in the namespace `shop`. (**A Kubernetes namespace is only a folder for names. It is not a network namespace, and it separates nothing in the network.**)

A namespace is good for more than names: you can give rights per namespace (**RBAC**: "team A may change only its own things") and limits (**quota**: "not more than 8 processors").

### The three networks

| Network | In k3s | Who has an address there |
| --- | --- | --- |
| **Node network** | yours, here 10.0.2.0/24 | The machines |
| **Pod network** | 10.42.0.0/16, each node gets a /24 | The pods |
| **Service network** | 10.43.0.0/16 | The Services. **Exists on no cable and no interface** |

**Who decides, who works?** A cluster has two kinds of machines, and their names come up everywhere:

| | Parts | In plain words |
| --- | --- | --- |
| **Control plane** | *API server* (the only door, `kubectl` talks to it), *etcd* (the memory), *scheduler* (which node gets the new pod?), *controllers* (is everything as ordered?) | The office |
| **Worker node** | *kubelet* (takes the orders), a *container runtime* (starts the containers) | The workshop |

**Which ports lie between them?** The kubelet reports to the API server on TCP **6443**. If the reports stop, the node becomes `NotReady` after about 50 seconds (40 in older versions). In the other direction, `kubectl logs` and `kubectl exec` go through the API server to the kubelet on TCP **10250**. So if everything runs, but `logs` hangs, look at 10250 in the firewall.

If the office is closed for an hour, the machines in the workshop go on running. Only nobody takes new orders.

**One year after the installation, `kubectl` suddenly says `certificate has expired`.** With **kubeadm**, the certificates of the control plane and of the administrator are valid for one year. An upgrade of the cluster renews them. Whoever never upgrades falls into this hole. `kubeadm certs check-expiration` shows the dates, and `kubeadm certs renew all` renews them. Then restart the parts of the control plane, and copy the new `admin.conf`.

They must not overlap, neither with each other nor with your company. You choose the ranges **at the installation**. Later it is very hard. With k3s:

```bash
curl -sfL https://get.k3s.io | sudo sh -s - --cluster-cidr 10.60.0.0/16 --service-cidr 10.61.0.0/16
```

`sh -s -` passes the rest on to the script. `--cluster-cidr` = range for the pods, `--service-cidr` = range for the Services.

### Read the files

You tell Kubernetes what you want in a file in **YAML**: pairs `name: value`, and **indentation** shows what belongs together. `- ` begins an entry of a list. `{ app: web }` is a short form for pairs on one line. ([More on YAML](/networking/40-automation/#json-and-yaml).) Every object has four parts:

| Part | Meaning |
| --- | --- |
| `apiVersion` | Which version of the rules for this kind of object |
| `kind` | What is it? Pod, Deployment, Service ... |
| `metadata` | Its name, its namespace, its labels |
| `spec` | **What you want** |

`kubectl apply -f shop.yaml` gives the file to the cluster. Kubernetes then works until reality fits it.

**A label** is a sticker with a name and a value, freely chosen: `app: web`. Others find the pods by it. This is part of the file in our lab:

```yaml
kind: Deployment
metadata:
  name: web
spec:
  replicas: 2
  selector:
    matchLabels: { app: web }
  template:
    metadata:
      labels: { app: web }
    spec:
      containers:
        - name: web
          image: busybox:stable
          readinessProbe:
            httpGet: { path: /, port: 8080 }
            periodSeconds: 3
```

(Shortened.) You rarely make pods yourself. A **Deployment** does it: "there shall **always** be 2 copies (`replicas`) of this pattern (`template`)". If one dies, it makes a new one, with a new name and a **new address**. The name shows where it comes from: `web-56f56c6cc9-2qm8l` = Deployment, number of this version of the pattern, random.

```console
$ kubectl -n shop get pods --show-labels
NAME                   READY   STATUS    RESTARTS   AGE   LABELS
client                 1/1     Running   0          96m   app=client
web-56f56c6cc9-2qm8l   1/1     Running   0          96m   app=web,pod-template-hash=56f56c6cc9
web-56f56c6cc9-6mhlg   1/1     Running   0          96m   app=web,pod-template-hash=56f56c6cc9
```

**The readiness probe** asks each container: "can you work?" Here: `GET /` on port 8080, every 3 seconds. Without a good answer, the pod keeps running, but it is **not ready** and gets no requests.

**Errors at every update, some seconds long?** An old pod is told to stop (**SIGTERM**), and in the same moment its removal from the list of the Service begins. But the news needs a moment to reach all nodes, so requests still arrive. Cure: let the pod wait some seconds before it stops (`preStop` with a short `sleep`), let the program finish its open requests within `terminationGracePeriodSeconds`, and start the new pod before the old one goes (`maxUnavailable: 0`). The other half of the cure is the readiness probe above: without it, the new pod gets requests before it can work.

### Rule 1: every pod has an own address

A **pod** is the smallest unit: one or more containers that share **one** network namespace. They reach each other through `localhost` and cannot both use the same port.

The basic rule of Kubernetes: **every pod can reach every other pod directly, without NAT**, no matter on which node.

**And to the world outside?** There, the pod usually appears with the address of its **node** (source NAT). So a firewall outside cannot tell two pods apart, and tomorrow the pod runs on another node with another address. If the partner wants one fixed address: an **egress gateway** (one exit with a fixed address), or own nodes for this program, or a rule for all nodes outside and a NetworkPolicy inside.

```console
$ kubectl -n shop get pods -o wide
NAME                   READY   STATUS    RESTARTS   AGE   IP          NODE   NOMINATED NODE   READINESS GATES
client                 1/1     Running   0          34s   10.42.0.9   lab    <none>           <none>
web-56f56c6cc9-2qm8l   1/1     Running   0          57s   10.42.0.8   lab    <none>           <none>
web-56f56c6cc9-6mhlg   1/1     Running   0          62s   10.42.0.7   lab    <none>           <none>
```

`-o wide` = more columns. Name; **READY** ready containers of all; state; restarts; age; **address of the pod**; node. (The last two are for special cases.)

Inside:

```console
$ kubectl -n shop exec client -- ip addr show eth0
2: eth0@if27: <BROADCAST,MULTICAST,UP,LOWER_UP,M-DOWN> mtu 1450 qdisc noqueue qlen 1000
    link/ether 22:6b:24:6f:c7:c9 brd ff:ff:ff:ff:ff:ff
    inet 10.42.0.9/24 brd 10.42.0.255 scope global eth0
$ kubectl -n shop exec client -- ip route
default via 10.42.0.1 dev eth0
10.42.0.0/24 dev eth0 scope link  src 10.42.0.9
10.42.0.0/16 via 10.42.0.1 dev eth0
```

`exec client -- COMMAND` runs a command in the pod. You know everything here: a veth (`eth0@if27`), its other end sits on the host in the bridge `cni0` with 10.42.0.1. And the MTU of **1450** tells you: there is VXLAN.

### CNI: who lays the cables?

Kubernetes itself does not lay cables. It calls a plugin, over the interface **CNI** (container network interface): "here is a new pod, give it a network". Well-known ones:

| Plugin | How it connects the nodes |
| --- | --- |
| **Flannel** (in k3s) | VXLAN, simple |
| **Calico** | BGP without a tunnel, or IPIP/VXLAN. Strong policies |
| **Cilium** | eBPF: programs directly in the kernel. Can replace kube-proxy, sees layer 7 |
| Clouds | Pods get real addresses of the VPC (AWS VPC CNI) |

**With a tunnel or without?**

| | Tunnel (VXLAN) | Routed (BGP) |
| --- | --- | --- |
| What must the normal network know? | Only the addresses of the nodes | The networks of the pods, too: the routers must learn them by BGP, or all nodes lie in one layer 2 network |
| MTU | 50 bytes smaller | Full |
| In a capture | Packets in packets | The real addresses of the pods |
| Good for | Networks that you cannot change | Your own data centre |

With Flannel, on each node:

```console
$ ip -d link show flannel.1
14: flannel.1: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1450 ...
    vxlan id 1 local 10.0.2.15 dev enp0s2 srcport 0 0 dstport 8472 ... nolearning ...
```

(`dev enp0s2`: the real card below the tunnel. `srcport 0 0`: the kernel chooses the source port itself.)

(Shortened.) VNI 1, own address, UDP port **8472** (not 4789!), and it does not learn by itself, because Flannel writes the entries. **If UDP 8472 is blocked between the nodes, pods on the same node reach each other, and pods on different nodes do not.** This is a classic.

If the plugin is missing or broken, new pods hang in `ContainerCreating`, and the node is `NotReady`. `kubectl describe pod NAME` shows the reason at the bottom under Events.

**Read the state of a pod like a sentence:**

| `kubectl get pods` shows | Meaning | Next step |
| --- | --- | --- |
| `Pending` | No node has room (CPU, memory, disk) | `kubectl describe pod NAME` |
| `ContainerCreating` for long | Network or volume is missing | `kubectl describe pod NAME` |
| `ImagePullBackOff` | The image cannot be fetched: name, version, login | Name in the YAML file |
| `CrashLoopBackOff` | The program starts and ends, again and again | `kubectl logs NAME --previous`: the last words of the one before |

### Service: a rule, not a device

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web
  namespace: shop
spec:
  type: NodePort
  selector: { app: web }
  ports:
    - port: 80
      targetPort: 8080
      nodePort: 30080
```

| Line | Meaning |
| --- | --- |
| `selector` | **All pods with this label** belong to it. This is the only connection |
| `port` | Port of the Service |
| `targetPort` | Port **in the container** |
| `nodePort` | Port on every node (30000 to 32767) |

```console
$ kubectl -n shop get service web
NAME   TYPE       CLUSTER-IP      EXTERNAL-IP   PORT(S)        AGE
web    NodePort   10.43.192.154   <none>        80:30080/TCP   5m9s
$ kubectl -n shop get endpointslices
NAME        ADDRESSTYPE   PORTS   ENDPOINTS             AGE
web-p5rmh   IPv4          8080    10.42.0.7,10.42.0.8   5m13s
```

CLUSTER-IP is the fixed address. PORT(S): port of the Service, then port on the node. **EndpointSlice** is the list of who belongs to the department: **all** pods with a fitting label. Behind each one stands whether it is **ready**. Only ready ones get requests.

**A trap:** `get endpointslices` prints **all** addresses, also those of pods that are not ready. We gave our two pods a wrong readiness probe:

```console
$ kubectl -n shop get pods
NAME                   READY   STATUS    RESTARTS        AGE
web-84cbf98445-ft8pm   0/1     Running   0               86s
web-84cbf98445-z9js4   0/1     Running   0               87s
$ kubectl -n shop get endpointslices
NAME        ADDRESSTYPE   PORTS   ENDPOINTS               AGE
web-p5rmh   IPv4          8080    10.42.0.15,10.42.0.14   104m
$ kubectl -n shop describe endpointslices
  - Addresses:  10.42.0.15
    Conditions:
      Ready:    false
```

(Shortened.) The list looks healthy, and yet nobody gets an answer. So look at `READY` in `get pods`, or at `Ready:` in `describe endpointslices`.

You cannot find 10.43.192.154 on any interface. **kube-proxy** writes rules on every node:

```text
chain KUBE-SVC-E3PXEPMWAWIUT6ZV {
    meta random & 2147483647 < 1073741824 counter packets 5 bytes 300 jump KUBE-SEP-UM3A2LXHYVPZKJBR
    ...
chain KUBE-SEP-UM3A2LXHYVPZKJBR {
    ip protocol tcp  meta l4proto tcp counter packets 5 bytes 300 dnat to 10.42.0.7:8080
chain KUBE-SEP-MYWAFWTBFL5RI6BK {
    ip protocol tcp  meta l4proto tcp counter packets 1 bytes 60 dnat to 10.42.0.8:8080
```

(Shortened, from `nft list table ip nat`.) `SVC` = one Service: throw a coin (random number below one half), then to one of the `SEP` (service endpoint). There: **DNAT** to the pod. That is a Service. No program stands in the way, only the kernel.

Therefore:

- **It is a layer 4 balancer.** With HTTP/2 and gRPC, everything stays at one pod.
- The distribution is random and not in turn. In our test, five of six requests went to the same pod.
- **`ping` to a Service is not a useful test:** the rules exist only for its ports.

Other modes: IPVS (being phased out), nftables (the modern successor), or eBPF without kube-proxy.

### Kinds of Services

| Type | Reachable | Use |
| --- | --- | --- |
| **ClusterIP** (default) | Only in the cluster | Between services |
| **NodePort** | On **every** node, high port | Tests, behind an own balancer |
| **LoadBalancer** | An address from outside | The cloud creates one. At home: MetalLB, or the one built into k3s |
| **ExternalName** | A CNAME to outside | |
| **Headless** (`clusterIP: None`) | DNS gives **all** pod addresses, no balancing | Databases, where each one is different |

**MetalLB** has two ways. *Layer 2*: one node answers ARP for the address, so all traffic goes through this one, and another takes over if it dies. *BGP*: your routers learn the address from several nodes and spread the connections. If you put an own balancer in front instead, it needs a health check to the NodePort of each node.

With a **StatefulSet** (a Deployment for databases) and a headless Service, each pod also gets a fixed name: `db-0.db.shop.svc.cluster.local`. So you can speak to exactly this one, for example the main database.

`externalTrafficPolicy: Local`: a node gives requests only to its own pods. Advantage: the application sees the real address of the client. With `Cluster` (default), it often sees the address of a node. The price: a node **without** such a pod does not answer at all (the load balancer must notice this with its health check), and the load is less even.

**Why the address of a node?** With `Cluster`, the node that gets the request may pass it to a pod on **another** node. The answer must come back over the first one. So this one writes its own address as the sender (source NAT). With `Local`, there is no second step, so no NAT.

### DNS

```console
$ kubectl -n shop exec client -- cat /etc/resolv.conf
search shop.svc.cluster.local svc.cluster.local cluster.local
nameserver 10.43.0.10
options ndots:5
$ kubectl -n shop exec client -- nslookup web.shop.svc.cluster.local
Server:		10.43.0.10
Address:	10.43.0.10:53

Name:	web.shop.svc.cluster.local
Address: 10.43.192.154
```

The server is **CoreDNS**, itself pods behind a Service. The full name: `SERVICE.NAMESPACE.svc.cluster.local`. Thanks to `search`, this is enough: `web` in the same namespace, `web.shop` from another one.

**`ndots:5`** means: a name with fewer than five dots is first tried with all `search` endings. `api.example.com` has two dots, so three useless questions are asked before the right one. With much traffic, this overloads CoreDNS. A dot at the end (`api.example.com.`) avoids it.

You can lower the number for one pod: `dnsConfig` with `options: [{ name: ndots, value: "2" }]`.

### From outside: Ingress and Gateway API

An own LoadBalancer for each of 40 services is expensive. So: **one** entrance on layer 7 that decides by host name and path.

- **Ingress:** the older, simple object. It needs an **ingress controller** (Traefik, HAProxy; the well-known ingress-nginx was retired in 2026). Without a controller, an Ingress object does nothing.
- **Gateway API:** the successor, with separate objects: `GatewayClass` (what kind), `Gateway` (the entrance with port and certificate, belongs to the platform team) and `HTTPRoute` (host and path, belongs to the application team).

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: { name: shop, namespace: shop }
spec:
  parentRefs: [{ name: main-gateway, namespace: infra }]
  hostnames: ["www.shop.example"]
  rules:
    - matches: [{ path: { type: PathPrefix, value: / } }]
      backendRefs: [{ name: web, port: 80 }]
```

"At the gateway `main-gateway`, send requests for this host and path to the Service `web`."

**The page shows a strange certificate called "Fake Certificate"?** The Ingress did not find its own. A Secret counts only in **its own** namespace, so it must lie in the same one as the Ingress: `kubectl create secret tls shop-tls -n shop --cert=shop.crt --key=shop.key`.

Several paths fit? The **longest** wins: `/api` before `/`. Nothing fits at all? Then a *default backend* answers, usually with 404. So a 404 can also mean: "the host name in your rule is wrong".

The whole way from outside: DNS, load balancer, node, gateway pod, pod of the application. (Good controllers go directly to the pods, without the rule of the Service.)

### NetworkPolicy: the firewall between pods

```scene
title Only the shop may go to the database
s box 0,0 "Shop" "app=shop" green
x box 0,1.4 "Something else" "app=test" red
d db 95,0.7 "Database"
s -- d
x -x d
s>d "allowed" green
```

By default, **everybody may talk to everybody**, over all namespaces. A NetworkPolicy changes this:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: { name: web-from-client, namespace: shop }
spec:
  podSelector:
    matchLabels: { app: web }
  policyTypes: [Ingress]
  ingress:
    - from:
        - podSelector:
            matchLabels: { app: client }
      ports: [{ protocol: TCP, port: 8080 }]
```

"To the pods `app: web`, only pods `app: client` may come, on TCP 8080."

**A pod without a network of its own:** with `hostNetwork: true`, a pod uses the address and the ports of the **node**. So each port exists only once per node, and a second pod with the same port stays `Pending`. And be careful: such a pod sees the traffic of the node, reaches services that listen only on its `127.0.0.1`, and NetworkPolicies usually do not count for it.

Four rules to understand them:

1. As soon as **one** policy selects a pod for one direction, everything in this direction is forbidden that is not allowed by **some** policy.
2. There are only permissions, no order and no "deny".
   With several conditions under `from`, the dash decides. **Two entries = OR:**

   ```yaml
   - from:
       - namespaceSelector: { matchLabels: { team: shop } }
       - podSelector: { matchLabels: { app: client } }
   ```

   "All pods from the namespaces of team shop, **or** pods `app: client` from **my own** namespace." **One entry = AND:**

   ```yaml
   - from:
       - namespaceSelector: { matchLabels: { team: shop } }
         podSelector: { matchLabels: { app: client } }
   ```

   "Only pods `app: client` **in** the namespaces of team shop." One dash more or less, and the door is wide open.
3. They are **stateful**: answers are free.
4. `port` is the port of the **pod** (8080), not of the Service (80), because the DNAT comes before.

**Egress and DNS:** if you forbid the way out, you forbid the questions to CoreDNS too. Then nothing works, and the message is `bad address 'web'`. So: always allow port 53 to `kube-system` (the namespace for the parts of Kubernetes itself, where CoreDNS runs) (see `policy.yaml` in the lab).

The plugin must support policies. Flannel alone does not, but k3s brings its own controller for it.

### Find the fault: from inside to outside

| Step | Question | Command |
| --- | --- | --- |
| 1 | Is the pod running and **ready**? | `kubectl get pods`, `describe pod`, `logs` |
| 2 | Does it answer directly? | `kubectl exec client -- wget -qO- http://10.42.0.7:8080` |
| 3 | **Are there endpoints?** | `kubectl get endpointslices` |
| 4 | Does the Service answer by address? | `wget http://10.43.192.154` |
| 5 | Does the name work? If no name works at all: does the DNS of the cluster live? | `nslookup web`, then `kubectl -n kube-system get pods,svc,endpointslices` |
| 6 | Is there a policy? | `kubectl get networkpolicies` |
| 7 | From outside: gateway, Ingress, load balancer | `kubectl describe`, logs of the controller |

**Step 3 finds most faults.** The list is empty (`<unset>`): the label does not fit the selector. Addresses are there, but no answer: look for `Ready: false` in `kubectl describe endpointslices`. Then the readiness probe fails. Wrong port in the list: `targetPort`.

If tools are missing in the image: `kubectl debug -it POD --image=busybox --target=CONTAINER` puts a helper into the same network. `kubectl port-forward service/web 8000:80` lays a tunnel to your computer, for a test without Ingress.

## Worked example

**Problem:** "The shop answers sometimes in 5 ms and sometimes in 5 seconds."

1. Pods are ready, few restarts, little load. Endpoints complete.
2. Direct test of each pod by address, 50 times: always 5 ms. So the application is fine.
3. By name: about each tenth request takes 5 seconds. **5 seconds is the time limit of a DNS question.** So a DNS packet gets lost.
4. `kubectl -n kube-system get pods -o wide`: two CoreDNS pods, on node A and node C. From node B, one of them does not answer.
5. Node C is new. Between B and C, UDP 8472 is not open in the security group: no VXLAN. Everything that is sent from B to a pod on C disappears.
6. Open the port. **Remember:** "sometimes" in Kubernetes often means "it depends on the node".

## Demo lab

Install k3s as above. Then in `learn/labs/networking`; put `alias k='sudo k3s kubectl -n shop'` into your shell.

1. `sudo ./37-kubernetes-networking/setup.sh`, and read `shop.yaml`.
2. `k get pods -o wide`, `k get service web`, `k get endpointslices`.
3. Several times: `k exec client -- wget -qO- http://web`. Which pod answers?
4. `curl http://127.0.0.1:30080/`: from outside, over the NodePort.
5. `k exec client -- ip addr show eth0`, then on the host `ip link | grep ^27:` (your number after `@if`).
6. **A pod dies:** in a second terminal, `k get endpointslices -w` (`-w` = watch: stay and show changes). Then `k delete pod -l app=web --wait=false` (`-l` = all with this label, `--wait=false` = do not wait for the end). The Deployment makes two new ones at once. The addresses change, the Service stays.
7. `sudo nft list table ip nat | grep 8080`: the DNAT rules.
8. **Policies:** `k apply -f 37-kubernetes-networking/policy.yaml`. The client still works. A foreign pod does not: `k run foreign --image=busybox:stable --restart=Never -- sleep 999`, wait, then `k exec foreign -- wget -T 3 -qO- http://web`. (`apply -f FILE`: give this file to the cluster. `run NAME --image=...`: make one single pod. `--restart=Never`: do not start it again at its end.)
9. `sudo ./37-kubernetes-networking/teardown.sh`

## Exercises

**Recall**

1. What are the three networks in a cluster?
2. What do the containers of one pod share?
3. Where does the address of a Service exist?

**Apply**

4. What is the full DNS name of the Service `db` in the namespace `prod`?
5. Write a policy in words: `db` accepts only `api` on 5432. Which pod is selected, which direction, which port?
6. Which type of Service: (a) database only for the application, (b) shop on AWS for the world, (c) quick test from your laptop?

**Troubleshoot**

7. `get endpointslices` shows two addresses, but the Service does not answer. The two pods are `Running`, `READY 0/1`. Why?
8. Pods on one node reach each other, but not those on another node. What do you check?
9. After "deny all" with egress, the application reports `bad address`. What is missing?

**Design**

10. 30 web services with own host names, one public address. How?
11. Your company uses 10.42.0.0/16. What must you do before the installation of k3s?
12. A gRPC service has three pods, but only one works. Why, and what are two ways out?

<details>
<summary>Solutions</summary>

1. Nodes, pods, Services.
2. The network namespace: address, ports, `localhost`.
3. Only in rules on every node, on no interface.
4. `db.prod.svc.cluster.local`
5. Pod selector `app: db`, Ingress, from `app: api`, TCP 5432.
6. ClusterIP; LoadBalancer (behind it a gateway); port-forward or NodePort.
7. The readiness probe fails. The pods are on the list, but marked `Ready: false` (`kubectl describe endpointslices`), and only ready ones get requests.
8. The connection between the nodes: UDP 8472 (or the port of your plugin), and MTU.
9. A permission for DNS: UDP and TCP 53 to kube-system.
10. One LoadBalancer, a gateway or ingress controller, one route per host name.
11. Choose other ranges: `--cluster-cidr` and `--service-cidr`. Later it is very hard to change.
12. One long HTTP/2 connection, balanced at layer 4. Headless Service with balancing in the client, or a proxy with layer 7 (service mesh, gateway).

</details>

## Break-fix scenario

Time limit: 20 minutes for all three. After `setup.sh`, one after the other: `sudo ./37-kubernetes-networking/break.sh 1`, then `2`, then `3`. The test is always `k exec client -- wget -T 3 -qO- http://web`. Repair with `k edit service web` (opens the object in an editor; save and leave it, and the change counts) or `k apply -f` with the original file.

**What the users report:** "The shop does not answer." Three times, three causes.

<details>
<summary>Solution</summary>

1. `k get endpointslices`: ENDPOINTS `<unset>`. `k describe service web`: `Selector: app=webshop`. `k get pods --show-labels`: `app=web`. Correct the selector.
2. `Connection refused`. The endpoints are there, but with port **80**: `10.42.0.7:80`. The container listens on 8080. Correct `targetPort: 8080`.
3. `wget: bad address 'web'`. The name is not resolved, but by address (`k get service web`) it works: so it is DNS. `k get networkpolicies`: `deny-all` with egress, and no permission for DNS. `k apply -f 37-kubernetes-networking/policy.yaml` brings `allow-dns` back.

For 1 and 2, `k apply -f 37-kubernetes-networking/shop.yaml` also restores the original.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What connects a Service with its pods?
- The name of the pods
+ The labels, through the selector
- The IP addresses in the YAML
! If they do not fit, the list of endpoints is empty.

? Can you find the cluster IP of a Service on an interface of the node?
+ No, with iptables it exists only in rules
- Yes, on cni0
- Yes, on flannel.1
! kube-proxy writes DNAT rules.

? A pod is Running, but not ready. Does it get requests from the Service?
- Yes
+ No
- Only every second one
! It stands in the EndpointSlice, but marked `Ready: false`, and kube-proxy leaves it out.

? Which part lays the network for new pods? Type the abbreviation.
~ cni
! Flannel, Calico, Cilium.

? Service port 80, container listens on 8080. Which line is right?
- port: 8080, targetPort: 80
+ port: 80, targetPort: 8080
- nodePort: 8080
! targetPort is the port in the container.

? What is allowed between pods if no NetworkPolicy exists?
+ Everything
- Nothing
- Only within the namespace
! The first policy that selects a pod changes that.

? Type the full name of the Service `api` in the namespace `test`.
~ api.test.svc.cluster.local
~ api.test.svc.cluster.local.
! From the same namespace, `api` is enough.

? A policy forbids all egress. What do people usually forget?
- ICMP
+ DNS on port 53
- SSH
! Then names no longer work.

? Which type of Service opens a port from 30000 to 32767 on every node? Type it.
~ nodeport
! LoadBalancer usually builds on it.

? You have written an Ingress object, but nothing happens. What is probably missing?
+ An ingress controller
- A NodePort
- A label at the node
! The object is only a wish, somebody must fulfil it.
```

## Common mistakes

- **Searching in the network when the pod is not ready.** Start with `get pods`.
- **Confusing `port` and `targetPort`.**
- **Using pod addresses in configuration files.**
- **Forgetting that a namespace does not separate the network.**
- **Policy with the port of the Service** instead of the pod.
- **Testing with `ping`.** Take `wget`, `curl` or `nc`.

## In production

- **Source ranges:** plan the pod network like any other: 110 pods per node, so a /24 for each node. In clouds with real addresses, subnets run out quickly.
- **Service mesh** (Istio, Linkerd): mTLS between all pods, retries, layer 7 rules.
- **Zones:** traffic between zones costs money. `trafficDistribution: PreferSameZone` (older name: `PreferClose`) prefers pods in the same zone.
- **Observability:** Hubble (Cilium) shows which pod talks to which and what was refused by a policy.
- **Conntrack table of the nodes:** many short connections and DNS fill it. NodeLocal DNSCache helps.

## Oral questions

1. *A pod calls `http://web`. What happens, step by step?* Strong answer: DNS with search, cluster IP, DNAT on the own node, veth and bridge or VXLAN, the way back. ([Service](#service-a-rule-not-a-device))
2. *A Service does not answer. How do you proceed?* Strong answer: pod, direct, endpoints, address, name, policy. ([Find the fault](#find-the-fault-from-inside-to-outside))
3. *ClusterIP, NodePort, LoadBalancer, Ingress: how do they build on each other?* Strong answer: layers, costs, layer 4 or 7. ([Kinds of Services](#kinds-of-services))
4. *How do NetworkPolicies work?* Strong answer: selection, only permissions, stateful, pod port, DNS, plugin. ([NetworkPolicy](#networkpolicy-the-firewall-between-pods))
5. *How do two pods on different nodes talk?* Strong answer: CNI, address range per node, VXLAN or BGP, MTU, port 8472. ([CNI](#cni-who-lays-the-cables))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `kubectl get pods -o wide` | Addresses and nodes |
| `kubectl get endpointslices` | Who is on duty? |
| `kubectl describe service NAME` | Selector, ports, endpoints |
| `kubectl exec POD -- COMMAND` | Test from inside |
| `kubectl debug -it POD --image=busybox` | Helper with tools |
| `kubectl port-forward service/NAME 8000:80` | Tunnel to you |
| `kubectl get networkpolicies -A` | All policies |
| `kubectl -n kube-system logs -l k8s-app=kube-dns` | Log of CoreDNS |

## Primary sources

- [Kubernetes: Services](https://kubernetes.io/docs/concepts/services-networking/service/), [DNS](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/), [network policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/)
- [Debug Services](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/), [Gateway API](https://gateway-api.sigs.k8s.io/)
- [k3s: networking](https://docs.k3s.io/networking), [Flannel](https://github.com/flannel-io/flannel)

```next
You know why a pod may die at any time without anybody noticing it.
You look at the invoice for the twenty servers in the cellar: electricity, cooling, a broken disk each month. "What if we did not have to own any of this?" asks Mira. You can rent a whole data centre, by the minute. But the first question of every beginner there is: "Why can my server not reach the internet?"
/networking/38-cloud-networking/ | Cloud networks
```
