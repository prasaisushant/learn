---
title: Cloud networking
description: Service models, regions and zones, VPC, subnets, route tables, gateways, security groups, peering, hybrid connections, private endpoints and costs.
sidebar:
  label: Cloud networking
  order: 38
---

*The examples use the names of AWS, with those of Azure and Google beside them. They come from the documentation of the providers. We did not run them, because they need a paid account.*

```story
You press a button on a web page. Forty seconds later, a server runs, in a building that you have never seen. No cable, no screw, no cellar.
It has an address. It has electricity. And it does not reach anything. "Is it broken?" asks Mira. "No," you say. "It is a room without a door. I have to **build** the door first."
```

```guess
? A company stored a list with millions of customers in the cloud, and everybody in the world could read it. Whose mistake is it usually?
- The cloud provider's
+ The company's own. It left the door open
! The provider guards the building. **You** guard your doors. This is called **shared responsibility**, and forgetting it has cost many companies their good name.
```

## The basics first

### A rented floor

"The cloud" is somebody else's data centre. You rent a piece of it, and you pay for the time. Your piece is separated from all others. It is called a **VPC**, virtual private cloud: a network that belongs only to you.

```scene
title Everything in it is an old friend with a new name
i internet 50,0 "Internet"
g router 50,1 "Internet gateway" "the front door"
a server 10,2 "Web server" "public subnet" green
b db 90,2 "Database" "private subnet" red
i -- g
g -- a
g -x b
```

| In the cloud | You know it as |
| --- | --- |
| VPC | Your own network |
| Subnet | A piece of it, a street |
| Internet gateway | The door to the internet |
| Route table | The signs of the router |
| Security group | The doorman, with memory |
| NAT gateway | Out yes, in no: like your router at home |

There is hardly anything new. **The whole module so far was the preparation for this.**

### Public or private?

There is no switch with the label "public". A subnet is public if there is **a sign to the internet gateway** in its route table. That is all.

```scene
title Three questions for "my server does not reach the internet"
s server 0,0.6 "Server"
r list 33,0.6 "Route table" "a sign to the door?"
f firewall 67,0.6 "Security group" "allowed?"
i internet 100,0.6 "Internet"
s -- r
r -- f
f -- i
step **1.** Is there a sign: "0.0.0.0/0 to the internet gateway"? | s>r "way out?" | hi r
step **2.** Does the server have a public address? With a private one, nobody can answer. | | hi s
step **3.** Does the security group allow it? | r>f "may I?" orange | hi f
step Three times yes: it works. | f>i "hello, world" green | hi i
```

```guess
? The database should fetch updates from the internet, but nobody may reach it from outside. What do you build?
- An internet gateway and a public address
+ A NAT gateway
! Out yes, in no. It is the same trick as at home, only rented.
```

### Two buildings, not one

A data centre can burn down. So the provider has several buildings in each region, some kilometres apart. Such a building (or a small group of buildings) is an **availability zone**. If your shop stands in two of them, it survives a fire.

```boxes
title One region, two zones, your shop in both
row Region
seg Zone A: web 1, database | a building | blue
seg Zone B: web 2, copy of the database | another building | green
```

### Who does what?

```cards
house | IaaS: rent a machine | You take care of the system, the updates and the program
gear | PaaS: rent a platform | You bring only your program
laptop | SaaS: rent the finished thing | You only use it, like web mail
```

The further to the right, the less work, and the less you can decide yourself.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [QoS and multicast](/networking/39-qos-and-multicast/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

In the cloud there are no cables, no switches and no racks for you. You click, and thirty seconds later there is a network. That is the good part. The bad part: one wrong click, and the database is public. Or the machine has internet, but nobody can reach it, and there is no cable that you could check.

The good news: under the new words are all your old friends. A **route table** is a route table. A **security group** is a stateful firewall. Whoever has understood the pages before needs only the translation.

## Objectives

After this page you can:

- explain IaaS, PaaS, SaaS and who is responsible for what
- plan a VPC with public and private subnets over several zones
- explain internet gateway, NAT gateway and route tables
- distinguish security groups and network ACLs
- connect networks: peering, transit gateway, VPN, direct line
- find out why a machine cannot be reached

## Prerequisites

- [Subnetting](/networking/04-subnetting/), [routing](/networking/14-routing/), [NAT](/networking/23-nat/)
- [Firewalls](/networking/30-firewalls-and-acls/), [load balancing](/networking/29-load-balancing/), [IPsec](/networking/34-ipsec-and-openvpn/)

## Mental model

A **rented floor in an office tower**. The tower, the lifts and the power belong to the landlord. On your floor, you decide: which rooms, which doors, who gets a key. You cannot see the floor of the neighbours, although it is directly under your feet. If your documents lie open on the table, it is not the fault of the landlord.

```mermaid
flowchart TB
  internet(("Internet")) --- igw["Internet gateway"]
  subgraph vpc["VPC 10.20.0.0/16"]
    igw --- alb["Load balancer"]
    subgraph a["Zone A"]
      puba["public 10.20.0.0/24<br/>NAT gateway"]
      appa["private app 10.20.10.0/24"]
      dba["private db 10.20.20.0/24"]
    end
    subgraph b["Zone B"]
      pubb["public 10.20.1.0/24<br/>NAT gateway"]
      appb["private app 10.20.11.0/24"]
      dbb["private db 10.20.21.0/24"]
    end
    alb --> appa
    alb --> appb
    appa --> dba
    appb --> dbb
  end
```

## In depth

### The words of the cloud

| Model | You get | You look after | Example |
| --- | --- | --- | --- |
| **IaaS** (infrastructure) | Machines, networks, disks | System, updates, program, data | EC2, Azure VM |
| **PaaS** (platform) | A place for your program | Program, data | App Engine, Azure App Service |
| **SaaS** (software) | A finished program | Users, data | Microsoft 365, Gmail |
| **FaaS** (functions, *serverless*) | A place for one single function | Only the code | AWS Lambda, Azure Functions |

**Serverless** does not mean "without servers". You only never see one. The provider starts your code when something happens (a picture was uploaded), and you pay per call. Good for rare jobs. The price: the first call after a pause is slow (*cold start*), each call has a time limit, and moving to another provider is hard.

> **In plain words:** IaaS is a rented kitchen, PaaS a restaurant kitchen with staff to which you bring your recipe, SaaS the finished meal.

**Shared responsibility:** the provider protects the building, hardware and hypervisor. You protect data, access and configuration. Almost all "break-ins into the cloud" are wrong settings of the customer.

**The most famous mistake: an open storage bucket.** A storage in the cloud has its **own** address on the internet. Your firewall and your private subnets do not stand in front of it. So switch on *block public access* for the whole account, and let a program check the settings. If somebody outside needs one file, give a link that expires (**signed link**).

| Kind | Meaning |
| --- | --- |
| **Public** | Shared data centres of a provider |
| **Private** | Only for one company |
| **Hybrid** | Own data centre **and** cloud, connected |
| **Community** | Several organizations with the same rules share one |
| **Multicloud** | Several providers |

- **Scalability:** can grow. **Up** (vertical): bigger machine. **Out** (horizontal): more machines.
- **Elasticity:** grows and **shrinks** automatically with the load. Two tips: a prepared image makes the start fast. And the health check needs a **grace period** that is longer than the start. Otherwise the cloud kills each new machine before it is ready, again and again.
- **Multitenancy:** many customers on the same hardware, separated. Usually nobody notices. Two dangers: a hole in the separation, and the **noisy neighbour** who takes your performance. Whoever may not share (law, secret data, licences by processor) books **dedicated** hardware, for much more money.
- **Shared or dedicated resources:** shared = your machine shares the host with others, cheap, the normal case. Dedicated = the host is only for you.
- **Metered:** you pay what you use. Two words on the bill: **ingress** = traffic **into** the cloud, usually free. **Egress** = traffic **out of** it, usually paid.
- **File synchronization** (OneDrive, Google Drive, Dropbox): the same files on the laptop, the phone and in the cloud. A change here is a change everywhere. If two people change the same file without a network, there is a **conflict** and two versions. **It is not a backup:** a deleted file is deleted everywhere, and files encrypted by ransomware are carefully copied to all devices. A backup keeps **older versions, separately**.

**The cloud is not endless.** Each account has limits per region (**quota**), for example 32 processors. If the automatic growth stops with `limit exceeded`, nothing is broken. You must ask for more. Do it before the big sale, because the answer can take days.

**One single connection has a limit, too.** Your machine may have 25 Gbit/s, but one TCP connection gets only a part of it, at AWS normally 5 Gbit/s. For a big copy, use several connections at the same time. Or put both machines close together (*placement group*), which allows more.

### Region and zone

- **Region:** a place such as Frankfurt. The choice decides latency, price and **data locality**.
- **Availability zone (AZ):** one or more data centres within a region, with their own power. Between zones: about 1 ms.
- The rule: **everything important in at least two zones.**

**What do two zones not protect against?** Against the loss of the whole **region**, and against your own wrong setting, which is copied into both. For that, you need a copy in a second region, and a way to send the users there (DNS). And the load balancer must stand in both zones, too. Otherwise it is the one thing that can die.

### VPC: your own network

| | AWS | Azure | Google |
| --- | --- | --- | --- |
| Network | **VPC** | VNet | VPC |
| Valid for | One region | One region | **Worldwide** |
| Subnet | **One zone** | Whole region | Whole region |
| Firewall at the machine | Security group | NSG | Firewall rules |
| Way out with public addresses | Internet gateway | Built in | Built in |
| Way out for private ones | NAT gateway | NAT Gateway | Cloud NAT |
| Connect many | Transit Gateway | Virtual WAN, hub | Network Connectivity Center |
| Direct line | **Direct Connect** | ExpressRoute | Cloud Interconnect |
| DNS | Route 53 | Azure DNS | Cloud DNS |

A VPC gets a private range such as 10.20.0.0/16. **It must not overlap** with your office or other VPCs. Keep a list ([IPAM](/networking/42-network-operations/)).

**100 TB must go into the cloud, and the line is slow?** The provider can lend you an encrypted box with disks (for example Azure Data Box). You fill it in your own house, and a courier takes it back. The best-known one was AWS Snowball, but AWS no longer offers it to new customers. It points to online copying, to devices of partners, or to its *Data Transfer Terminals*: places where you connect your own disks. This is better if the copy over the line would take longer than about a week, or would block the line for everybody.

In each subnet, AWS keeps **five** addresses: network, router (`.1`), DNS (`.2`), reserve (`.3`) and the last one. In a /28, 11 of 16 remain. The smallest is /28, the biggest /16. Azure also keeps five, Google four.

There is no layer 2 for you: **no broadcasts, no multicast** (without extras), no VLANs, no ARP spoofing. The "router" of the subnet is not a device but a function in every host. VRRP with a common address does not work either: for this, the API moves the address.

### Public or private: it depends on the route table

A subnet is not public because of its name. It is public because of its **route table**:

| Public | | Private | |
| --- | --- | --- | --- |
| Destination | Target | Destination | Target |
| `10.20.0.0/16` | local | `10.20.0.0/16` | local |
| `0.0.0.0/0` | **igw-...** | `0.0.0.0/0` | **nat-...** |

- `local`: everything in the VPC reaches everything, always there.
- **Internet gateway (IGW):** the door to the internet, in both directions. For machines **with a public address**. It translates 1:1. The machine itself sees only its private address (`ip addr` does not show the public one!).
- **NAT gateway:** for machines **without** a public address: out yes, in no. The classic one stands in the **public** subnet. One per zone, otherwise a failed zone takes the others with it. (New at AWS since the end of 2025: a **regional** NAT gateway. It needs no public subnet and covers all zones.)
- For IPv6: **egress-only internet gateway** = only outwards, without translation.

**The main table:** every VPC has one route table that comes with it. A subnet without its own **association** uses this one, and in it stands only `local`. So a wonderful route table that is joined to no subnet does nothing.

**Four things must be right for a machine to be reachable from the internet:**

1. Public address (Elastic IP = a fixed one).
2. Route `0.0.0.0/0` to the IGW.
3. The security group allows the port.
4. The network ACL allows both directions.

Plus the firewall in the machine itself, and a program that listens.

**The public address has changed overnight.** An automatic address belongs to you only as long as the machine runs. Stop it, and the address goes back and later belongs to **another customer**. For a name in the DNS, use a reserved address (Elastic IP) or the name of the load balancer. And delete old DNS records, otherwise your name leads to a stranger.

### Security group and network ACL

| | **Security group** | **Network ACL** |
| --- | --- | --- |
| At | The interface of the machine | The subnet |
| **Stateful** | **Yes** | **No:** allow the answers too (ports 1024 to 65535) |
| Rules | Only allow | Allow and deny |
| Evaluation | All together | By number, the first match counts |
| Default | In: nothing. Out: everything | The one that comes with the VPC: everything allowed. **One that you make: everything denied** |

The best trick: the source of a rule may be **another security group**.

| Group | Allows in | From |
| --- | --- | --- |
| `sg-lb` | 443 | 0.0.0.0/0 |
| `sg-app` | 8080 | **sg-lb** |
| `sg-db` | 5432 | **sg-app** |

No addresses. A new application machine gets `sg-app` and is allowed at once. In Azure, NSGs have rules with priorities, allow and deny, and are stateful, too.

**Why is the group better than an address range?** "Allow 10.0.2.0/24" also lets in every other machine in this subnet, also the forgotten one from last year. "Allow `sg-app`" lets in only machines that carry this group.

### Connect networks

```scene
title With three networks, direct lines are fine. With thirty, you need a centre
h router 50,0.8 "Transit gateway" "the crossing"
a cloud 0,0 "VPC 1"
b cloud 0,1.6 "VPC 2"
c cloud 100,0 "VPC 3"
d office 100,1.6 "Head office" "over VPN"
a -- h
b -- h
c -- h
d -- h
```

| Way | Is like | Remember |
| --- | --- | --- |
| **Peering** | A cable between two VPCs | **Not transitive:** A-B and B-C does not mean A-C. No overlapping ranges. Routes on both sides |
| **Transit gateway** | A router in the middle | For many networks. Costs per GB |
| **Site-to-site VPN** | [IPsec](/networking/34-ipsec-and-openvpn/) with BGP | In an hour, cheap, over the internet, two tunnels |
| **Direct Connect** and similar | Own line to the provider | Weeks to months, constant latency. **Not encrypted by itself.** A VPN as a reserve |
| **Private endpoint** (PrivateLink) | A service gets a private address in your subnet | Reach storage or databases without the internet |

**A transit gateway can also separate.** It has several route tables. Production and development each see only the shared services, and the shared services see both. Between production and development, there is simply **no route**. This protects you even if somebody makes a mistake in a security group.

**The tunnel is up, BGP is up, and no answer comes back.** Look at the **route table of the subnet** in the cloud. It needs a line "office network: VPN gateway". You can write it by hand, or switch on **route propagation**, so that the routes from BGP appear there. Without it, the answers follow `0.0.0.0/0` to the NAT gateway.

**Two routes to the same network: which one wins?** The more exact one, as always. If both are equally exact, a route written by hand beats a learned one. And the private line normally beats the VPN. So a VPN that announces a **smaller** network by mistake takes the traffic away from the expensive line.

**Same addresses on both sides?** After buying another company, both have 10.0.0.0/16. For now: NAT on both sides (each sees the other one under a different range), or only single services over a private endpoint. In the long run: give one side new addresses.

How many peerings for 10 VPCs with each other? 10 × 9 / 2 = 45. That is why there is the transit gateway.

**Endpoints save money:** without them, private machines load their data from the storage S3 through the NAT gateway, and pay for each GB. A **gateway endpoint** for S3 is free. It is only an entry in the route table, and exists only for S3 and DynamoDB (a database service of AWS). The **private endpoint** from the table above (*interface endpoint*) is a real interface with an address in your subnet, exists for nearly all services, and costs per hour and per GB.

### Load balancers

| AWS | Layer | For |
| --- | --- | --- |
| **ALB** | 7 | HTTP, by host and path, gRPC, WAF |
| **NLB** | 4 | TCP, UDP, fixed addresses, very fast |
| **GWLB** | 3 | Traffic through firewalls (with Geneve) |

**The two-firewall trap:** the question goes through firewall A, the answer through firewall B, and B knows nothing and drops it. In the cloud, two cures: a service that always sends both directions through the same firewall (GWLB; at the Transit Gateway of AWS, *appliance mode*), or the firewall writes its own address as the sender (source NAT), so that the answer must come back to it.

**Your own firewall machine passes nothing on?** The cloud throws away packets if neither sender nor target is the address of the machine itself (protection against false senders). For a firewall, a router or a NAT machine, you must switch this off: at AWS the **source/destination check**, at Azure switch on **IP forwarding** at its network card.

The health check comes from the balancer: its security group or address must be allowed at the machine. **"Target unhealthy"** is mostly just this, or the wrong path.

### Other parts

- **NFV and cloud gateways:** firewall, VPN and router as software.
- **Bastion / jump box:** one machine in the public subnet through which administrators come in. Better today: without an open port, over the service of the provider (AWS Session Manager, Azure Bastion, Google IAP).
- **Flow logs:** who talked to whom, allowed or not. The first tool for faults.
- **Metadata address `169.254.169.254`:** each machine asks here for its own data and access keys. Attackers love it: they make **your web server** fetch this internal address and show the answer (**SSRF**, server-side request forgery). Use only version 2 (IMDSv2) with a token.
- **DNS:** the resolver is at the second address of the VPC (`10.20.0.2`) or `169.254.169.253`. **Private hosted zones** answer only inside.

**And in the program itself,** against SSRF: fetch only from a list of allowed hosts, and refuse private addresses and `169.254.x.x`, also after a redirect. In addition, let the web server open only the connections to the outside that it needs.

**Is it perhaps the provider?** Before you search for hours, look at the status page of the provider and at the health messages in your own account, for your region and zone.

**No keys in the program.** Somebody writes the access key into the code, the code lands on GitHub, and an hour later strangers calculate on your bill. Give the machine a **role** instead (instance role, managed identity), with only the rights that it needs. The program then gets short-lived keys by itself. If a key is already public: revoke it at once.

Read a flow log:

```text
2 123456789012 eni-0a1b2c 198.51.100.7 10.20.0.15 51514 22 6 4 240 1767225600 1767225660 REJECT OK
```

Version, account, network interface, source, destination, **source port, destination port**, protocol (6 = TCP), packets, bytes, start, end (seconds since 1970), **ACCEPT or REJECT**, state of the logging. Here: somebody tried SSH and was refused.

### The network as code

Nobody should click networks together. With Terraform or OpenTofu, it is a file:

```hcl
resource "aws_vpc" "shop" {
  cidr_block           = "10.20.0.0/16"
  enable_dns_hostnames = true
}

resource "aws_subnet" "public_a" {
  vpc_id            = aws_vpc.shop.id
  cidr_block        = "10.20.0.0/24"
  availability_zone = "eu-central-1a"
}

resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.shop.id
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.shop.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }
}

resource "aws_route_table_association" "public_a" {
  subnet_id      = aws_subnet.public_a.id
  route_table_id = aws_route_table.public.id
}

resource "aws_security_group" "web" {
  vpc_id = aws_vpc.shop.id
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
```

A `resource` has a type and a name, by which the others refer to it (`aws_vpc.shop.id`). First the network, then a subnet in one zone, the door, a route table with a default route to the door, **the connection of table and subnet** (often forgotten), and a security group: 443 in, everything out (`-1` = every protocol). `terraform plan` shows what would change, `terraform apply` does it. More on [automation](/networking/40-automation/).

**Read the plan before you say yes.** `terraform plan` marks each line:

| Sign | Means |
| --- | --- |
| `+` | New |
| `~` | Changed, stays alive |
| `-` | Deleted |
| `-/+` | **Deleted and built anew** (`forces replacement`). An outage! |

**A `~`, although nobody has changed the code?** Then somebody changed the real thing by hand (**drift**). The plan always compares with reality. If you now say `apply`, Terraform puts back what stands in the code. So ask first who it was, and why.

Example: you make a subnet larger, and the plan says `-/+`. Then build a second, larger subnet, move the machines, and delete the old one last.

`enable_dns_hostnames`: machines with a public address also get a public DNS name. `from_port` and `to_port`: first and last port of a range. 0 together with protocol `-1` means all.

### What it costs

Traffic **in** is usually free. **Out to the internet, between regions and between zones costs money.** NAT gateways cost per hour and per GB. Public IPv4 addresses cost, too. A chatty application over three zones can have a surprising bill.

**Whose machine is this?** Give each thing **tags** (labels): `owner=web-team`, `env=test`. Then you can divide the bill, find the person, and say to a program "switch off everything with `env=test` at 8 in the evening".

## Worked example

**Problem:** "My new web server in the cloud cannot be reached. The browser waits and waits."

1. **Waits** (timeout), not "refused": something drops, or there is no way.
2. **Address:** the web page of the provider (console) shows the public address 203.0.113.80 for this machine. In the browser stands `10.20.0.15`? No, the public one. Good.
3. **Route table of the subnet:** only `local`. The default route to the IGW is missing. Terraform had the table, but the association was forgotten, so the subnet uses the main table of the VPC. (A quick test on the machine: `curl -m 3 https://checkip.amazonaws.com`. It normally prints your public address. Here it also waits in vain: the machine cannot get out either.)
4. After the repair: still timeout. **Flow log:** `... 443 6 ... REJECT`. The security group allows only 80.
5. Now: "connection refused". **Progress!** The packet arrives, but nobody listens. `ss -tln`: nginx listens only on 80. The certificate had been missing.
6. Order to remember: **address, route, group, ACL, own firewall, program.**

## Demo lab

Without an account, you can build the logic of a VPC with the tools of this module. Take the lab of the page [Firewalls](/networking/30-firewalls-and-acls/) and translate:

1. `sudo ./30-firewalls-and-acls/setup.sh`
2. Say what each part is in the cloud: `fw` (IGW, NAT gateway and router together), `dmz` (public subnet), `inside` (private subnet), `203.0.113.50` (Elastic IP).
3. **Private subnet without a NAT gateway:** `on fw nft flush table ip nat`. Now `on pc curl -m 2 http://203.0.113.1/` fails. Why does the packet go out, but no answer comes?

   <details>
   <summary>Answer</summary>

   Without the translation, the sender stays 10.1.0.10. The question arrives, but the internet knows no way back to a private address.

   </details>

4. **Take away the route:** `on fw nft -f /run/netlab/rules.nft`, then `on web ip route del default`. What does `on internet curl -m 2 http://203.0.113.50/` say? This is the case of the worked example.

   <details>
   <summary>Answer</summary>

   It waits and ends with a timeout. The request reaches web, but web has no route for the answer.

   </details>

5. `sudo ./30-firewalls-and-acls/teardown.sh`

**With an account:** this costs nothing or some cents if you delete it at once. First set a budget alarm.

1. Install Terraform (or OpenTofu, then the command is `tofu`) by the instructions on its web page.
2. Give it access: in the console under *IAM* (users and rights), make a **test** user and an **access key** for it (an ID and a secret: name and password for programs). Install the AWS command line, run `aws configure`, and enter both. Never write keys into the file. (The budget alarm: in the console under *Billing*, *Budgets*. You get a mail when the costs pass your limit.)
3. Make an empty folder, and in it a file `main.tf`. At its top:

   ```hcl
   terraform {
     required_providers {
       aws = { source = "hashicorp/aws" }
     }
   }

   provider "aws" {
     region = "eu-central-1"
   }
   ```

   It says: we need the plugin for AWS, and work in Frankfurt. Below it, the resources from above.
4. In this folder:

   ```bash
   terraform init
   terraform plan
   terraform apply
   terraform destroy
   ```

   `init` loads the plugin. `plan` only shows: "6 to add". `apply` shows it again and builds after your `yes`. `destroy` removes everything.
5. Before `destroy`, look in the console under *VPC*: the subnet, its route table (is the IGW in it?), and *Subnet associations*. Delete the block `aws_route_table_association`, run `plan` and `apply`, and look again: the subnet has fallen back to the main table. That is the fault of the worked example.

(The part with an account: not run by us.)

## Exercises

**Recall**

1. What makes a subnet public?
2. Where does a NAT gateway stand, and why there?
3. Which is stateful: security group or network ACL?

**Apply**

4. Plan 10.50.0.0/16 for three zones with public, application and database subnets.
5. How many machines fit into a /27 at AWS?
6. SaaS, PaaS or IaaS: (a) you rent Linux machines, (b) Microsoft 365, (c) you upload code, and it runs?

**Troubleshoot**

7. VPC A is connected with B, and B with C. From A to C nothing works. Why?
8. A private machine cannot load updates. What are the four points that you check?
9. You make a **new** network ACL with one rule, "allow 443 in", and join it to the subnet. The web page does not work. Why?

**Design**

10. Company with 12 VPCs and two offices. How do you connect them?
11. A bank needs constant latency to the cloud and encryption. What do you take?
12. The application reads 40 TB per month from S3, from private subnets. What do you change?

<details>
<summary>Solutions</summary>

1. The default route to an internet gateway.
2. In the public subnet, because it needs a public address and the way over the IGW itself.
3. The security group.
4. For example: public 10.50.0.0/24, .1, .2; application 10.50.16.0/20, 10.50.32.0/20, 10.50.48.0/20; database 10.50.100.0/24, .101, .102. The rest stays free.
5. 32 - 5 = 27.
6. IaaS, SaaS, PaaS.
7. Peering is not transitive. Direct peering A-C or a transit gateway.
8. NAT gateway there and in a public subnet; route `0.0.0.0/0` to it in the table of the private subnet; outgoing rules of group and ACL; DNS.
9. It has no memory: the answers to ports 1024 to 65535 must be allowed outwards.
10. Transit gateway, the offices with VPN to it, own route tables for test and production.
11. Direct Connect, over it MACsec or IPsec, and a VPN as a reserve.
12. A gateway endpoint for S3: no costs for NAT.

</details>

## Break-fix scenario

Time limit: 10 minutes, on paper. A colleague sends you this description. Find **four** faults.

- VPC `10.20.0.0/16`, connected by VPN with the office `10.20.0.0/20`.
- Load balancer in subnet P1. Route table of P1: `10.20.0.0/16 local`.
- Application in subnet A1. Security group: `8080 from 0.0.0.0/0`. Default route to the NAT gateway in subnet **A1**.
- Database in the same single zone, security group: `5432 from sg-lb`.

<details>
<summary>Solution</summary>

1. Office and VPC overlap: 10.20.0.0/20 lies inside the /16. The VPN cannot decide where to send. One must be renumbered.
2. P1 has no route to an internet gateway. The load balancer cannot be reached.
3. The NAT gateway stands in the private subnet A1. It must be in a public one, otherwise it would have to go out through itself.
4. The database allows the load balancer instead of `sg-app`. The application cannot get in.

Also not good: the application allows 8080 from everywhere (better `sg-lb`), and everything is in one zone.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What makes a subnet in AWS public?
- Its name
+ A route 0.0.0.0/0 to an internet gateway
- A security group
! And machines in it need a public address.

? Which of the two is stateful?
+ Security group
- Network ACL
- Both
! With the ACL, you must allow the answers yourself.

? Machines in a private subnet should load updates. What do they need?
- An Elastic IP for each
+ A NAT gateway
- A peering
! Out yes, in no.

? You rent virtual machines and manage the system yourself. Which model? Type the abbreviation.
~ iaas
! PaaS takes the system off your hands, SaaS everything.

? A is peered with B, B with C. Does A reach C?
- Yes
+ No
- Only with IPv6
! Peering is not transitive.

? How many addresses of each subnet does AWS keep for itself? Type the number.
= 5
~ five
! Network, router, DNS, reserve, last one.

? What does elasticity mean?
- Bigger machines
+ Growing and shrinking automatically with the load
- Two regions
! You pay only what you need.

? Which connection has constant latency and does not go through the internet?
- Site-to-site VPN
+ Direct Connect
- Internet gateway
! ExpressRoute at Azure, Cloud Interconnect at Google.

? The database should accept only the application servers. What is the best source in the rule?
- 0.0.0.0/0
- The addresses of all servers
+ The security group of the application
! New servers are allowed automatically.

? Who is responsible for a storage that was opened to the public by mistake?
- The provider
+ The customer
- Nobody
! Shared responsibility: configuration and data are yours.
```

## Common mistakes

- **Too small or overlapping ranges.** Changing them later means building anew.
- **Everything in one zone.**
- **`0.0.0.0/0` on port 22 or 3389.** Attackers find it within minutes.
- **Forgetting the association of the route table.**
- **Looking for the public address in `ip addr`.**
- **Forgotten resources** that cost money: NAT gateways, addresses, load balancers.
- **"But I switched it off!"** A stopped machine costs no computing time (in Azure, only if it says *deallocated*). But its disk goes on costing, and often its public address, too.

## In production

- **Landing zone:** separate accounts for production, test and network, connected through a hub. Firewalls in the middle look at everything.
- **IPv6:** saves NAT and address costs.
- **EKS, AKS, GKE:** pods get addresses from the VPC. Plan big subnets, or a second range (100.64.0.0/10).
- **Tools:** Reachability Analyzer (AWS), Network Watcher (Azure), Connectivity Tests (Google) calculate the way and name the blocking rule.

## Oral questions

1. *Design a network for a web shop in the cloud.* Strong answer: VPC range, two or three zones, public only for the balancer, groups in a chain, NAT per zone, endpoints. ([Mental model](#mental-model))
2. *A machine cannot be reached from the internet. How do you proceed?* Strong answer: address, route, group, ACL, own firewall, program; timeout or refused; flow log. ([Worked example](#worked-example))
3. *Security group or network ACL?* Strong answer: stateful, place, deny, groups as a source. ([Security group and network ACL](#security-group-and-network-acl))
4. *How do you connect the office with the cloud?* Strong answer: VPN first, direct line, reserve, BGP, encryption, ranges. ([Connect networks](#connect-networks))
5. *What does shared responsibility mean?* Strong answer: border depends on IaaS, PaaS, SaaS, with examples. ([The words of the cloud](#the-words-of-the-cloud))

## Cheat sheet

| Old word | Cloud word |
| --- | --- |
| Data centre network | VPC, VNet |
| Stateful firewall at the server | Security group, NSG |
| Router access list | Network ACL |
| Internet router | Internet gateway |
| PAT | NAT gateway |
| MPLS line to the data centre | Direct Connect, ExpressRoute |
| Core router | Transit gateway |
| tcpdump at the switch | Flow logs, traffic mirroring |

## Primary sources

- [AWS: VPC user guide](https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html), [flow log records](https://docs.aws.amazon.com/vpc/latest/userguide/flow-log-records.html)
- [Azure: virtual network](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-overview), [Google Cloud: VPC](https://cloud.google.com/vpc/docs/vpc)
- [NIST SP 800-145: definition of cloud computing](https://csrc.nist.gov/pubs/sp/800/145/final)

```next
You know that the cloud is made of old friends, and which three questions repair nearly everything.
Saturday evening, everything runs: the shop, the backup, 60 guests on the Wi-Fi. And in the middle of it, an important phone call that sounds like a robot under water. The line is not even full. But the voice must stand in a queue, behind 4000 packets of the backup.
/networking/39-qos-and-multicast/ | QoS and multicast
```
