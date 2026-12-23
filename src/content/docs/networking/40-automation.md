---
title: Network automation
description: JSON and YAML, REST APIs with curl, Ansible with templates, idempotence and drift, NETCONF, RESTCONF and YANG, Terraform, controllers, and AI with good prompts.
sidebar:
  label: Automation
  order: 40
---

*Tested on Ubuntu 26.04.1 LTS with ansible-core 2.20.1, FRR 10.5.1, Python 3.14 and jq. The Cisco parts come from the documentation of Cisco. We did not run them.*

## Why this matters

A new time server must be entered on 80 switches. By hand: log in, three lines, save, log out. Four minutes each, more than five hours in all. On the 37th, you mistype. On the 52nd, the telephone rings, and you forget to save. Nobody notices, until the next power failure.

With automation, it takes two minutes, all 80 are the same, and tomorrow the same program tells you whether they **still** are. The price: a mistake now also hits 80 devices in two minutes. So this page is not only about how to write it, but also about how to do it **safely**.

## Objectives

After this page you can:

- read and write JSON and YAML
- use a REST API with `curl`: methods, codes, tokens
- configure several routers with Ansible from one template
- explain idempotence, drift and source of truth, and find drift
- place NETCONF, RESTCONF, YANG, Terraform and controllers
- use AI sensibly: write a good prompt and check the result

## Prerequisites

- [HTTP](/networking/26-http/)
- [OSPF](/networking/15-ospf/)
- [Network operations](/networking/42-network-operations/) (change management) fits well beside it
- SSH with keys, from the Linux module

## Mental model

**Recipe instead of cook.** By hand, you are the cook: every plate is a bit different. With automation, you write the recipe. The kitchen cooks 80 plates from it, all the same. And if you want less salt, you change **the recipe**, not 80 plates.

- The **inventory** is the guest list: who gets a plate?
- The **variables** are the special wishes: "table 2 without nuts".
- The **template** is the recipe.
- The **playbook** says: in which order.

```mermaid
flowchart LR
  git["Git:<br/>inventory, template,<br/>playbook"] --> mgmt["mgmt 10.9.0.5<br/>Ansible"]
  api["Source of truth<br/>(REST API)"] --> mgmt
  mgmt -->|"SSH"| r1["r1 10.9.0.11"]
  mgmt -->|"SSH"| r2["r2 10.9.0.12"]
  mgmt -->|"SSH"| r3["r3 10.9.0.13"]
```

## In depth

### JSON and YAML

Programs need data in a fixed form.

**JSON:**

```json
{
  "name": "r1",
  "address": "10.9.0.11",
  "active": true,
  "vlans": [10, 20],
  "location": { "room": "2.14", "rack": 3 }
}
```

- `{ }` = **object**: pairs of `"key": value`. The key always in double quotes.
- `[ ]` = **array**: a list in order.
- Values: text in `"..."`, number, `true`, `false`, `null`, object, array.
- A comma **between** the entries, **none after the last one**. No comments.

**YAML** says the same with indentation, easier for people:

```yaml
name: r1
address: 10.9.0.11
active: true
vlans:
  - 10
  - 20
location:
  room: "2.14"
  rack: 3
```

- Indentation with **spaces, never tabs**. It decides what belongs together.
- `- ` = entry of a list. `#` = comment.
- Trap: `2.14` without quotes is a number, `no` can become "false". In doubt, use quotes.

**XML** (`<name>r1</name>`) is the oldest one, used by NETCONF.

`jq` reads JSON on the command line:

```console
$ curl -s http://10.9.0.5:8000/api/devices | jq -r '.[] | .name + " " + .address'
r1 10.9.0.11
r2 10.9.0.12
r3 10.9.0.13
```

`.[]` = each entry of the list, `|` = pass on, `.name` = this field, `-r` = without quotes.

### REST APIs

An **API** is an entrance for programs. **REST** uses HTTP: the address says **what**, the method says **what to do with it**.

| CRUD | Method | Example | Good answer |
| --- | --- | --- | --- |
| **C**reate | POST | `POST /api/devices` | 201 Created |
| **R**ead | GET | `GET /api/devices/r1` | 200 OK |
| **U**pdate | PUT (replace), PATCH (change a part) | `PATCH /api/devices/r1` | 200 |
| **D**elete | DELETE | `DELETE /api/devices/r1` | 204 No Content |

In the lab, first without permission:

```console
$ curl -s -i -X POST -d '{"name":"sw9"}' http://10.9.0.5:8000/api/devices
HTTP/1.0 401 Unauthorized
Content-Type: application/json
Content-Length: 36

{"error": "token missing or wrong"}
```

Then with it:

```console
$ curl -s -i -X POST -H 'Authorization: Bearer lab-token' -H 'Content-Type: application/json' -d '{"name":"sw9","address":"10.9.0.29","role":"switch"}' http://10.9.0.5:8000/api/devices
HTTP/1.0 201 Created
Content-Type: application/json
Content-Length: 58

{"name": "sw9", "address": "10.9.0.29", "role": "switch"}
```

(Two header lines left out.) `-X` method, `-H` header, `-d` data, `-i` show the headers of the answer, `-s` no progress bar.

**Ways of authentication:** **basic** (name and password in each request, only over HTTPS), **API key**, **token** (bearer, limited in time), **OAuth 2.0** (another service gives the token). Codes: 400 = your data are wrong, 401 = who are you, 403 = you may not, 404 = does not exist, 429 = too fast, 5xx = the server is at fault.

### Ansible

Ansible needs **no program on the devices** (agentless), only SSH. (Puppet and Chef have an agent on each device that fetches the configuration itself: **pull** instead of **push**.)

**1. The inventory**, `inventory.yml`: who, and what is special about him?

```yaml
routers:
  hosts:
    r1:
      ansible_host: 10.9.0.11
      loopback: 10.255.0.1
      links:
        - { name: to-r2, address: 10.0.12.1/30 }
    r2:
      ansible_host: 10.9.0.12
      loopback: 10.255.0.2
      links:
        - { name: to-r1, address: 10.0.12.2/30 }
        - { name: to-r3, address: 10.0.23.1/30 }
```

`routers` = a group. `ansible_host` = where Ansible connects to. `loopback` and `links` are our own variables. What is the same for all is in `group_vars/routers.yml`.

**2. The template**, `templates/frr.conf.j2`, in the language **Jinja2**:

```text
interface lo
 ip address {{ loopback }}/32
 ip ospf area {{ ospf_area }}
exit
{% for link in links %}
interface {{ link.name }}
 description Link {{ link.name }}
 ip address {{ link.address }}
 ip ospf area {{ ospf_area }}
exit
{% endfor %}
```

`{{ ... }}` = put the value here. `{% for ... %}` = repeat for each link.

**3. The playbook**, `site.yml`:

```yaml
- name: Configure the routers
  hosts: routers
  gather_facts: false
  tasks:
    - name: Write the configuration
      ansible.builtin.template:
        src: frr.conf.j2
        dest: /etc/frr/frr.conf
        owner: frr
        mode: "0640"
      notify: Load the configuration

    - name: Load it now, before the check
      ansible.builtin.meta: flush_handlers

    - name: Check that OSPF has neighbors
      ansible.builtin.command: vtysh -c "show ip ospf neighbor json"
      register: ospf
      changed_when: false
      when: not ansible_check_mode
      retries: 10
      delay: 3
      until: (ospf.stdout | from_json).neighbors | length == links | length

  handlers:
    - name: Load the configuration
      ansible.builtin.command: vtysh -b
```

| Part | Meaning |
| --- | --- |
| `hosts: routers` | For this group |
| `gather_facts: false` | Do not collect data about the devices first (faster) |
| `ansible.builtin.template` | A **module**: fill the template and store it there |
| `notify` + `handlers` | Only **if something has changed**: load the configuration |
| `meta: flush_handlers` | Run the waiting handlers now, not only at the end |
| `register`, `until`, `retries`, `delay` | Keep the output, repeat up to 10 times every 3 s, until the number of neighbours is right |
| `changed_when: false` | This command only reads |
| `when: not ansible_check_mode` | Skip it in the test run |

**The check at the end is the best part.** The playbook does not say "I have sent it" but "it works".

### Idempotent

```console
$ ansible-playbook site.yml
PLAY RECAP *********************************************************************
r1                         : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
r2                         : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`ok` = steps that succeeded, `changed` = of them, changed something, `unreachable` = no connection, `failed` = error, `skipped`, `rescued` (error caught), `ignored`.

And the second time:

```console
r1                         : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

**`changed=0`.** This is **idempotence**: running it twice does the same as once. You describe the **state** ("the file looks like this"), not the way ("add this line").

> **In plain words:** "The light should be on" is idempotent. "Press the switch" is not: the second time, it is dark.

### Test run, and find drift

```console
$ ansible-playbook site.yml --check --diff
--- before: /etc/frr/frr.conf
+++ after: ...frr.conf.j2
 interface to-r3
- description test, delete me
+ description Link to-r3
  ip address 10.0.23.1/30
  ip ospf area 0
- ip ospf cost 5000
  ip ospf network point-to-point
changed: [r2]
```

(Shortened.) `--check` changes nothing. `--diff` shows the difference: `-` is on the device and would disappear, `+` would come. Here somebody has worked by hand on r2. **This is drift**, and this command, run every night, finds it.

**A trap from our own lab:** after the real run, the **file** was right, but `show running-config` still had `ip ospf cost 5000`. Why? `vtysh -b` reads the file and only **adds**. A line that is missing in the file is not deleted from the running state. This is the difference between **merge** (add) and **replace** (make it exactly like this). Good tools for network devices can do both: `state: merged` or `state: replaced` in the Cisco modules of Ansible, `configure replace` on IOS, `frr-reload.py` for FRR. Know which one you are using.

### Source of truth and dynamic inventory

Where is it written how the network **should** be? In **one** place: Git, or a database such as NetBox. Everything else is created from it. In a **dynamic inventory**, Ansible does not read a file but asks this place:

```console
$ ansible-inventory -i inventory-api.py --graph
@all:
  |--@ungrouped:
  |--@routers:
  |  |--r1
  |  |--r2
  |  |--r3
```

`inventory-api.py` is a script that asks our API and prints JSON. If somebody enters a fourth router there, it is in the next run without any change in the files.

### Infrastructure as code: the whole way

1. The configuration is in **Git** (**source control**). Every change is a **commit**, on an own **branch**.
2. **Pull request:** a colleague reads the difference. If two change the same line, there is a **conflict**: somebody must decide.
3. **CI** checks automatically: is the YAML valid (`ansible-lint`)? `--check` against a test network?
4. **Merge:** the program brings it to the devices, first to one (**canary**), then to 10 %, then to all (`serial: 1` or `serial: "10%"` in the playbook).
5. Something is wrong? **`git revert`**, and run it again.

**Passwords never into Git.** Use `ansible-vault`, a secret store, or variables of the pipeline.

### Ansible or Terraform?

| | **Ansible** | **Terraform**, OpenTofu |
| --- | --- | --- |
| Made for | Configuring existing devices | **Creating** things: cloud, networks, machines |
| Style | Steps in order (each one describes a state) | Only the final state (**declarative**) |
| Memory | None | **State file**: what have I created? |
| Language | YAML | HCL |
| Test run | `--check --diff` | `terraform plan` |

Often both: Terraform builds, Ansible sets up.

### NETCONF, RESTCONF, YANG

Logging in with SSH and reading text that was made for people (**screen scraping**) breaks with each new software version. Therefore devices got interfaces for programs:

| | **NETCONF** | **RESTCONF** | **gNMI** |
| --- | --- | --- | --- |
| Way | SSH, TCP **830** | **HTTPS** | gRPC |
| Data | XML | JSON or XML | Protobuf |
| Strength | Several steps as one **transaction**, candidate configuration, way back | Simple, like any REST | **Telemetry**: the device sends values all the time |

**YANG** is the language that describes **which** data exist: "an interface has a name, an MTU between 68 and 9216, ...". NETCONF and RESTCONF carry data that fit to a YANG model.

On Cisco IOS XE:

```text
R1(config)# restconf
R1(config)# ip http secure-server
R1(config)# netconf-yang
```

```text
curl -s -u admin:PASSWORD -H 'Accept: application/yang-data+json' \
  https://10.9.0.20/restconf/data/ietf-interfaces:interfaces/interface=GigabitEthernet1
```

Behind `/restconf/data/` stands the **name of the YANG model**, a colon, and then the way to the data. The answer is JSON with name, description, addresses.

### Ways of managing a network

| | How | Good for |
| --- | --- | --- |
| **Device by device** | CLI | A few devices, faults |
| **Controller** (on-premises) | Catalyst Center: one place, rules for all ("intent"), **assurance** (is it really so?) | Campus |
| **Cloud-managed** | Meraki dashboard | Many small places |
| **Automation** | Ansible, Terraform, Python | Everything with an API |

Controllers have a REST API themselves (northbound). So you automate the controller, and not each device. More in [SDN](/networking/35-tunnels-and-overlays/#sdn-the-brain-comes-out-of-the-box).

### AI in network work

- **Machine learning** finds patterns: "This load is unusual for a Tuesday" (anomalies), predicts when a line will be full, recognizes devices.
- **Generative AI** (language models) writes text: explains an output, suggests a configuration, writes a playbook, summarizes logs.
- **Agentic AI** also **acts**: it plans steps, uses tools (runs `show` commands, opens tickets), looks at the result and goes on. Therefore: **least privilege** (first only reading), **a person approves** changes, everything is logged.

**A good prompt** has four parts:

| Part | Bad | Good |
| --- | --- | --- |
| **Persona** | | "You are an experienced network engineer for Cisco IOS XE 17." |
| **Instructions and context** | "ACL for web" | "Write a named extended ACL. 10.1.5.0/24 may reach 10.2.0.80 only on TCP 443. Log everything else. It is bound inbound on Gi0/1." |
| **Output format** | | "Only the commands, with a remark above each line. Then a table with three tests." |
| **Data classification** | The complete running-config with passwords | **Only what may leave the company.** Replace addresses, names and keys by examples |

**Data classification** is the most important one. Public, internal, confidential, secret: what class is the text that you paste, and may this service see it? Passwords, keys, customer data: never.

**And always check.** Language models invent commands that look right (**hallucination**). They do not know your network. So: read every line, try it in the lab, `--check`, a second person. **You** are responsible, not the tool.

## Worked example

**Task:** "All 80 switches need the new time server 10.9.0.60, and the old one 10.9.0.50 must go."

1. **Look first**, without changing: which ones have which server? A read-only playbook collects `show running-config | include ntp`. Result: 76 have .50, three have none, one has .61 (a typing error of 2023).
2. **Variable:** `ntp_servers: [10.9.0.60]` in `group_vars`.
3. **Merge or replace?** The module only adds. The old one would stay. So `state: replaced`.
4. `--check --diff` on one switch: one line gone, one new. Good.
5. **One** switch for real, then `show ntp associations`: it takes minutes until `*` appears. The first look says "not synchronized": wait, do not panic.
6. `serial: "10%"`: if more than one fails, stop (`max_fail_percentage: 0`).
7. The check at the end: `synchronized` on all 80. Two are unreachable: they are written down, not forgotten.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. Needed: `sudo apt install ansible-core jq`. The management computer `mgmt` really logs in to the three routers over SSH.

1. `sudo ./40-automation/setup.sh`, then `cd 40-automation`.
2. **API:** `on mgmt curl -s http://10.9.0.5:8000/api/devices | jq`. Create `sw9` as above, change its address with `PATCH`, delete it. Ask for it afterwards: which code?
3. **Reachable?** `on mgmt ansible routers -m ping`. (This is not an ICMP ping: it logs in and starts Python.)
4. `on mgmt ansible-playbook site.yml --check --diff`: read what would happen.
5. `on mgmt ansible-playbook site.yml`. Then `sudo ../cli r2 -c 'show ip ospf neighbor'` and `sudo ../cli r1 -c 'show ip route ospf'`.
6. Run it again: `changed=0`.
7. **Change the recipe:** another text for `banner` in `group_vars/routers.yml`. Run `--check --diff`, then for real.
8. `on mgmt ansible-inventory -i inventory-api.py --graph`
9. `cd .. && sudo ./40-automation/teardown.sh`

## Exercises

**Recall**

1. What does idempotent mean?
2. Which four CRUD operations exist, and which HTTP methods belong to them?
3. What are the four parts of a good prompt?

**Apply**

4. Find the three errors: `{ "name": "r1", vlans: [10, 20], "active": True, }`
5. Write in YAML: a list `dns` with 10.0.0.53 and 10.0.1.53, and `site` with name "Berlin" and floors 3.
6. Which `jq` prints only the names of all devices with the role `switch`? (`select(.role == "switch")` keeps only these.)

**Troubleshoot**

7. The API answers 401, then after a correction 403. What was it first, and what is it now?
8. The playbook reports `changed=1` at every run, although nobody changes anything. What is wrong?
9. The file on the router is right, but the running configuration still has an old line. Why?

**Design**

10. You start with automation in a company where everything is done by hand. What are your first three steps?
11. How do you prevent a faulty template from switching off 80 devices?
12. An AI agent should help with faults. What may it do, and what not?

<details>
<summary>Solutions</summary>

1. Several runs have the same result as one.
2. Create POST, read GET, update PUT/PATCH, delete DELETE.
3. Persona, instructions with context, output format, data classification.
4. `vlans` without quotes; `True` must be `true`; comma after the last entry.
5. For example:

   ```yaml
   dns:
     - 10.0.0.53
     - 10.0.1.53
   site:
     name: Berlin
     floors: 3
   ```

6. `jq -r '.[] | select(.role == "switch") | .name'`
7. First: not logged in (token). Now: known, but not allowed to do this.
8. A step is not idempotent, for example a `command` without `changed_when`, or a template with the current time in it.
9. It was only merged, not replaced.
10. First only reading: backup of configurations and inventory in Git. Then drift reports. Then small harmless changes (NTP, banner) with `--check`.
11. Pull request, `--check --diff`, test network, one device first, `serial`, a check at the end of each step, a stop at the first error.
12. Read, compare, explain, suggest. Changes only after approval by a person, with an own account with few rights, and everything logged.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `setup.sh` and `ansible-playbook site.yml`, then `sudo ./break.sh` (in the directory `40-automation`).

**What the users report:** "The traffic to r3 takes a strange way since yesterday. And a colleague wants to roll out his new inventory `/run/netlab/inventory.yml`. Please check both **before** anything is changed."

<details>
<summary>Solution</summary>

1. `on mgmt ansible-playbook -i /run/netlab/inventory.yml site.yml --check --diff`. Two differences:
   - **r2**, interface `to-r3`: `description test, delete me` and `ip ospf cost 5000` are on the device but not in the template. Drift: somebody worked by hand.
   - **r3**: `10.0.23.2/30` would become `10.0.32.2/30`. A typing error (32 instead of 23). It would cut the link between r2 and r3. **Do not roll out**, send it back to the colleague.
2. Repair r2 with the **right** inventory: `on mgmt ansible-playbook site.yml`. The description is right again.
3. But `sudo ../cli r2 -c 'show running-config' | grep cost`: `ip ospf cost 5000` is still there. `vtysh -b` only adds. Remove it: `sudo ../cli r2 -c 'configure terminal' -c 'interface to-r3' -c 'no ip ospf cost'`.
4. **So that it does not come back:** write the cost explicitly into the template (`ip ospf cost {{ link.cost | default(10) }}`), then any other value is overwritten. And talk with the person who did it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You run a playbook twice, and the second time it reports changed=0. What is this property called?
- Declarative
+ Idempotent
- Agentless
! The state is already as described.

? Which HTTP method creates a new entry? Type it.
~ post
! PUT replaces, PATCH changes a part.

? What does `{ }` mean in JSON?
+ An object with keys and values
- A list
- A comment
! Lists have square brackets.

? What describes the possible data of a device for NETCONF and RESTCONF?
- Jinja2
+ YANG
- HCL
! A data model.

? Which TCP port does NETCONF use? Type the number.
= 830
! Over SSH.

? What does Terraform have that Ansible does not have?
+ A state file
- An inventory
- A test run
! It remembers what it has created.

? The API answers 403. What does it mean?
- The address does not exist
+ You are known, but not allowed to do this
- The server is overloaded
! 401 = not logged in.

? What is the best first step before you roll out a change?
- Run it on all devices at night
+ `--check --diff`, then one device
- Switch off the monitoring
! Look first, then small, then all.

? What must not be in a prompt to a public AI service?
- The wanted output format
+ Passwords and confidential configurations
- The software version
! Data classification comes first.

? What makes an AI "agentic"?
- It answers faster
+ It plans steps and uses tools itself
- It only recognizes pictures
! So give it few rights, and approve changes.
```

## Common mistakes

- **Automating chaos.** First order and names, then automation.
- **Tabs in YAML.**
- **Changing by hand "only this once".** The next run deletes it, or worse: it does not.
- **No limit on the number of devices at once.**
- **Everything in one file of 2000 lines.** Use roles and small templates.
- **Copying AI answers without reading them.**

## In production

- **GitOps** (Argo CD, Flux): a program in the cluster compares Git and reality all the time, and corrects.
- **Python** with Netmiko, NAPALM or Nornir, if a playbook becomes too complicated.
- **Zero-touch provisioning:** a new switch gets its address and the place of its script by DHCP.
- **Tests for networks:** Batfish calculates from the configurations whether A reaches B, without any device.
- **Telemetry** instead of SNMP polling: the devices send, every second.

## Oral questions

1. *What are the advantages and the dangers of automation?* Strong answer: equal, fast, documented; but mistakes multiply; protection. ([Why this matters](#why-this-matters))
2. *Explain idempotence, and why it is so important.* Strong answer: state instead of step, repeat without fear, drift. ([Idempotent](#idempotent))
3. *What happens from the pull request to the device?* Strong answer: review, CI, check, canary, rollout, check, revert. ([Infrastructure as code](#infrastructure-as-code-the-whole-way))
4. *NETCONF, RESTCONF, SSH with text: compare.* Strong answer: transport, data, transaction, YANG, screen scraping. ([NETCONF, RESTCONF, YANG](#netconf-restconf-yang))
5. *How do you use AI in your work without causing damage?* Strong answer: data classes, prompt, check, lab, rights, approval. ([AI in network work](#ai-in-network-work))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `ansible GROUP -m ping` | Can I log in? |
| `ansible-playbook site.yml --check --diff` | Only show |
| `ansible-playbook site.yml --limit r2` | Only one device |
| `ansible-inventory --graph` | Groups |
| `ansible-vault encrypt FILE` | Protect secrets |
| `curl -X POST -H ... -d ... URL` | Use an API |
| `jq '.[].name'` | Pick from JSON |
| `terraform plan`, `apply` | Show, do |

| | |
| --- | --- |
| Agentless, push | Ansible (SSH), Terraform (APIs) |
| Agent, pull | Puppet, Chef |
| Northbound, southbound | To programs, to devices |

## Primary sources

- [Ansible: getting started](https://docs.ansible.com/ansible/latest/getting_started/index.html), [network automation](https://docs.ansible.com/ansible/latest/network/index.html)
- [RFC 8259: JSON](https://www.rfc-editor.org/rfc/rfc8259), [YAML 1.2](https://yaml.org/spec/1.2.2/), [jq manual](https://jqlang.org/manual/)
- [RFC 6241: NETCONF](https://www.rfc-editor.org/rfc/rfc6241), [RFC 8040: RESTCONF](https://www.rfc-editor.org/rfc/rfc8040), [RFC 7950: YANG](https://www.rfc-editor.org/rfc/rfc7950)
- [Cisco: programmability guide for IOS XE](https://www.cisco.com/c/en/us/support/ios-nx-os-software/ios-xe-17/products-installation-and-configuration-guides-list.html)
