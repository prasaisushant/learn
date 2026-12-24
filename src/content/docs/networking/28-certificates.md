---
title: Certificates
description: What is inside a certificate, chains and authorities, an own CA, automatic renewal with ACME, mutual TLS, revocation, and the typical faults.
sidebar:
  label: Certificates
  order: 28
---

*Tested on Ubuntu 26.04.1 LTS with OpenSSL 3.5.5, nginx 1.28.3 and certbot 4.0.0. We tested ACME against Pebble, the test authority of Let's Encrypt, inside our lab, not against the real one.*

```story
Sunday, 00:00:01. The web shop dies. Not a server fails, not a line. Every browser in the world shows a red page: "Your connection is not private."
The shop runs perfectly behind it. What happened at midnight? A **date** passed. The passport of the shop is out of date.
```

```guess
? Large companies such as Microsoft and Spotify have had outages because of this. Of what?
- A computer virus
+ A certificate that nobody had renewed
- A fire
! It is one of the most embarrassing faults, because the date was known months before. At the end of this page, it cannot happen to you any more.
```

## The basics first

### A passport for a server

A stranger says: "I am Asha." Do you believe it? You ask for a passport. Why do you believe a **passport**? You do not know the stranger, but you know the **state** that made it.

A **certificate** is exactly this, for a server:

```boxes
title What stands in a certificate
row
seg Name | shop.bluecup.example | blue
seg Public key | the open padlock | orange
row
seg Valid until | the date! | red
seg Signature | of the office that made it | green
```

The office that makes certificates is called a **CA**, certificate authority. Your browser and your operating system bring a list of about 100 to 150 such offices that they trust.

### How the browser checks

```scene
title The browser as a border officer
b laptop 5,0.5 "Browser"
s server 95,0.5 "shop.bluecup.example"
b -- s
step "Your passport, please." | b>s "who are you?" | hi b
step The server shows its certificate. It is not secret. | s>b "certificate" green | hi s
step **Is the name right?** I wanted shop.bluecup.example, and this name stands in it. | | hi b
step **Is the date right?** Not too early, and not out of date. | | hi b
step **Is the signature from an office that I trust?** | | hi b
step **Is it really yours?** The server must prove that it has the private key that fits. A stolen copy of the passport is not enough. | b>s "prove it" orange ; s>b "proof" green | hi s
```

If only one answer is "no", the red page appears.

### The chain

The large offices keep their stamp in a safe, because if it is stolen, everything is lost. So they do not sign passports themselves. They sign the stamp of a smaller office, and this one does the daily work:

```scene
title A chain of trust
r lock 5,0.5 "Root CA" "known to the browser"
i office 50,0.5 "Intermediate CA" "the daily office"
s server 95,0.5 "Your server"
r -- i
i -- s
r>i "I trust this office" green
i>s "I trust this server" green
```

Your server must send **two** documents: its own passport **and** the paper of the small office. If the second one is missing, the browser cannot close the chain. This is the most frequent mistake, and it is a mean one: some browsers know the small office already and show no error. "It works for me!"

```guess
? The shop works in your browser. The app of a partner says: "unable to get local issuer certificate". What is probably missing?
+ The certificate of the intermediate CA, which the server should send along
- The internet connection of the partner
! Your browser had it from another visit. The app does not. You just diagnosed a fault that costs companies whole days.
```

### Free, and by itself

You can get certificates for nothing, for example from **Let's Encrypt**. A program on your server asks for it, proves that the name belongs to you, and renews it again and again, without any human. This is the cure for the Sunday at midnight. And a second one: an alarm **two weeks** before the date, in case the program fails.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Load balancing](/networking/29-load-balancing/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

On 3 February 2020, Microsoft Teams was dead for about three hours, worldwide. The reason: a certificate had expired. It happened to Spotify, LinkedIn, Ericsson and to thousands of small companies too. Nobody attacks, nothing breaks. A date passes, and everything stops.

Certificates are identity cards for computers. This page shows how they work, how you make them, and how you make sure that **nobody ever has to think of the date again**.

## Objectives

After this page you can:

- read a certificate field by field
- explain the chain from the server to the root, and what every client must have
- build an own authority with OpenSSL
- explain ACME with HTTP-01 and DNS-01, and set up automatic renewal with a hook
- set up mutual TLS, and lock out a stolen certificate
- find the usual faults with two commands

## Prerequisites

- [TLS](/networking/27-tls/)

## Mental model

A certificate is a **passport**.

| Passport | Certificate |
| --- | --- |
| Name and photo | Name (SAN) and **public key** |
| Issued by the state | Issued by a **CA** (certificate authority) |
| Valid from, to | Not Before, Not After |
| Stamp, hologram | **Signature** of the CA |
| The border officer does not know you, but he knows the state | Your browser does not know the server, but it knows the CA |

The passport is not secret. You show it to everybody. What proves that it is **yours** is your face: only you have it. For a server, this is the **private key**.

States do not work with one big stamp for everything. The root is in a safe. It signs only a few offices, and these make the passports:

```mermaid
flowchart TD
  root["Root CA<br/>signs itself<br/>is installed in your computer"] --> inter["Intermediate CA<br/>signed by the root<br/>the server must send it"]
  inter --> www["www.shop.example<br/>signed by the intermediate<br/>the server sends it"]
  inter --> anna["anna<br/>a certificate for a person"]
```

## In depth

### Read a certificate

```console
$ openssl x509 -in www.pem -noout -text
Certificate:
    Data:
        Version: 3 (0x2)
        Serial Number:
            69:a5:44:bc:7b:8a:5f:36:25:6e:ff:d6:1f:91:df:4e:99:5a:6b:72
        Signature Algorithm: ecdsa-with-SHA256
        Issuer: O=Lab, CN=Lab Intermediate CA
        Validity
            Not Before: Dec 23 09:06:24 2026 GMT
            Not After : Mar 23 09:06:24 2027 GMT
        Subject: CN=www.shop.example
        Subject Public Key Info:
            Public Key Algorithm: id-ecPublicKey
                Public-Key: (256 bit)
                pub:
                    04:9e:e2:16:a8:ef:2e:0b:33:4c:fb:0c:6a:66:8e:
                    ...
        X509v3 extensions:
            X509v3 Subject Alternative Name:
                DNS:www.shop.example, DNS:shop.example
            X509v3 Extended Key Usage:
                TLS Web Server Authentication
            X509v3 Key Usage: critical
                Digital Signature
            X509v3 Basic Constraints: critical
                CA:FALSE
            X509v3 Authority Key Identifier:
                27:DB:EB:EC:36:03:B0:AD:80:10:C6:0B:89:D4:85:1E:49:9C:34:DC
            X509v3 Subject Key Identifier:
                2B:4B:9D:17:C5:89:11:93:3F:B7:BA:AD:A2:9D:2D:C4:CE:02:27:1E
    Signature Algorithm: ecdsa-with-SHA256
    Signature Value:
        30:44:02:20:05:77:ba:4a:...
```

`x509` is the name of the format. `-in` file, `-noout` do not print the coded form, `-text` everything readable. (Two long numbers are shortened.)

| Field | Meaning |
| --- | --- |
| Version | Always 3 |
| **Serial Number** | Number at this CA. Needed to lock it |
| Signature Algorithm | How the CA has signed |
| **Issuer** | Who issued it |
| **Validity** | From, to, always in GMT (UTC) |
| **Subject** | For whom. `CN` common name, `O` organisation, `C` country |
| Subject Public Key Info | Kind and value of the public key |
| **Subject Alternative Name (SAN)** | **The names that count.** Browsers ignore the CN |
| **Extended Key Usage** | For what: here only for web **servers**. `TLS Web Client Authentication` for users |
| Key Usage | What the key may do |
| **Basic Constraints: CA:FALSE** | May not issue other certificates. A CA has `CA:TRUE`. With `pathlen:0`, it may sign only servers and users, no further CA below it |
| Authority, Subject Key Identifier | Fingerprints, to find the right issuer |
| `critical` | Who does not understand this field must refuse |
| Signature Value | The stamp |

**A CA only for certain names:** with **Name Constraints** in its certificate, a CA may sign only names below `asia.corp.example`, for example. The client checks this. Without it, each CA below the root can sign **every** name.

Short questions: `openssl x509 -in FILE -noout -subject -issuer -dates -ext subjectAltName`.

A **wildcard** `*.shop.example` is valid for `www.shop.example`, but **not** for `shop.example` and **not** for `a.b.shop.example`. Practical, but one stolen key opens all.

How much was checked? **DV** (domain validated): only that you control the domain. Automatic, free. **OV, EV**: the company too. Browsers do not show a difference any more.

**All three encrypt equally strongly.** DV, OV and EV differ only in the question "who was checked?". With **OV**, the authority checks that the organisation exists and owns the domain. **EV** is the strictest check, with fixed rules: the legal name, the number in the company register, the address, and whether the person who orders is allowed to do so.

**So an attacker can have a real certificate, too.** DV proves only control over a **name**. Whoever can change what the name shows (its web page or its DNS) gets a valid certificate. And for his own name `bank-login-secure.example`, he gets one anyway. The lock means "encrypted to this name", not "honest".

**Certificates for programs** (**code signing**): the maker signs the program. The user sees who made it, and that nobody has changed it. Without this, Windows warns: "Unknown publisher".

### The files

| Ending, text inside | Content |
| --- | --- |
| `.pem`, `.crt`, `.cer` with `-----BEGIN CERTIFICATE-----` | Certificate, as text (Base64) |
| `.key` with `-----BEGIN PRIVATE KEY-----` | **Private key. Secret!** |
| `.csr` with `BEGIN CERTIFICATE REQUEST` | The application to the CA |
| `fullchain.pem` | Certificate **plus** intermediate |
| `.der` | The same as binary data |
| `.p12`, `.pfx` | Everything in one file with a password. Windows, Java |

**Make such a file yourself:** `openssl pkcs12 -export -inkey app.key -in app.crt -certfile chain.crt -out app.pfx`. It asks for a password, which protects the private key inside. Send the file and the password by **two different ways**, and delete every copy after the import, also on the PC in between.

Several certificates can stand one after the other in a PEM file. First the one of the server, then the intermediate.

### The chain, and the most frequent fault

The client has only the **roots** (Ubuntu: more than 100 in `/etc/ssl/certs`, package `ca-certificates`). It gets the certificate of the server. Who signed it? "Lab Intermediate CA". The client does not know this one. **So the server must send the intermediate too.**

**A new authority, and old devices do not know it.** Then an older, known root also signs the new one (**cross-signing**). Now there are two chains, and an old phone can use the one with the old root.

```console
$ openssl verify -CAfile root.pem www.pem
CN=www.shop.example
error 20 at 0 depth lookup: unable to get local issuer certificate
error www.pem: verification failed
$ openssl verify -CAfile root.pem -untrusted inter.pem www.pem
www.pem: OK
```

`-CAfile` whom I trust, `-untrusted` more certificates for building the chain. "Depth 0" is the server certificate, 1 the intermediate, 2 the root.

What makes this fault so confusing: **it works in the browser, but not with curl, Java or the app.** Browsers remember intermediates from other pages, or fetch them. Programs do not. So always test with curl.

### An own authority

For internal names (`wiki.corp.example`, databases, VPN), you can make your own CA. The steps in the lab are in `pki.sh`. The core:

```bash
# 1. root: a key, and a certificate that signs itself
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out root.key
openssl req -x509 -new -key root.key -subj "/O=Lab/CN=Lab Root CA" -days 3650 \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -out root.pem

# 2. server: a key and an application (CSR)
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out www.key
openssl req -new -key www.key -subj "/CN=www.shop.example" -out www.csr

# 3. intermediate: the same steps, but signed by the root and with CA:TRUE
printf 'basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n' > inter.ext
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out inter.key
openssl req -new -key inter.key -subj "/O=Lab/CN=Lab Intermediate CA" -out inter.csr
openssl x509 -req -in inter.csr -CA root.pem -CAkey root.key -days 1825 -extfile inter.ext -out inter.pem

# 4. the intermediate signs the server
printf 'subjectAltName=DNS:www.shop.example\nextendedKeyUsage=serverAuth\n' > www.ext
openssl x509 -req -in www.csr -CA inter.pem -CAkey inter.key -days 90 -extfile www.ext -out www.pem
```

- `genpkey`: make a key. `EC` with the curve `prime256v1`.
- `req -x509`: a certificate directly, instead of an application. `-subj` the name. `-addext` additional fields.
- `req -new`: the application. It contains the public key and is signed with the private one. **The private key never leaves the server.**
- `x509 -req`: sign an application. `-CA`, `-CAkey` with what. `-extfile`: a text file with the fields, for example `subjectAltName=DNS:www.shop.example`. `keyCertSign`: this key may sign certificates, `cRLSign`: and lists of locked ones. `serverAuth`: for web servers, shown as `TLS Web Server Authentication` (`clientAuth` for users).

**Why not a public CA for them?** It issues certificates only for names in the public DNS, and only if you prove that the name is yours. For `erp01.corp.local` or only `erp01`, nobody can prove this, so all public CAs refuse. The other way out: use names below a domain that you really own (`erp01.corp.example.com`). With a check by DNS, the server itself need not be reachable from the internet.

**Key and application in one command**, as many guides show it:

```bash
openssl req -new -newkey rsa:2048 -noenc -keyout /tmp/app.key -out /tmp/app.csr -subj "/CN=app.shop.example" -addext "subjectAltName=DNS:app.shop.example,DNS:app2.shop.example"
```

`-newkey rsa:2048` makes a new RSA key of 2048 bits, `-noenc` saves it without a password (older guides write `-nodes`), `-keyout` and `-out` are the two files.

Then every computer must trust the root. On Ubuntu:

```bash
sudo cp root.pem /usr/local/share/ca-certificates/lab-root.crt
sudo update-ca-certificates
```

(The ending must be `.crt`.) On Windows: group policy. Firefox and Java have their own lists.

**Where do certificates lie in Windows?** `certlm.msc` opens those of the **computer**, `certmgr.msc` those of the **user**. The right drawer counts:

| Certificate | Folder |
| --- | --- |
| Root CA | *Trusted Root Certification Authorities* |
| Issuing CA (intermediate) | *Intermediate Certification Authorities* |
| Your own, with private key | *Personal* |

A root in the wrong folder has no effect, and the warning stays.

**"In the browser it works, but not in the program."** Many programs have a list of their own and do not look at that of the system. Java: `keytool -importcert -cacerts -file root.pem -alias company` puts your root into its list `cacerts`. Python with the library requests: `REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt` before the start. This is the list of Ubuntu, with your root in it after `update-ca-certificates`. The file **replaces** the own list of Python. So do not name only `root.pem`, otherwise all public pages fail. Containers bring their own list, too, so the root must go **into the image**.

**Whoever has the root key can pretend to be every page in the world for these computers.** So: root key offline, the intermediate for daily work. Better than own scripts: `step-ca`, HashiCorp Vault, or the service of your cloud.

**Why not sign directly with the root?** If the key of the **intermediate** is stolen, the root locks it and signs a new one, and you issue the server certificates again. The trust on the clients stays as it is. (But the lock works only for clients that read the list of the root. The others believe the stolen one until it expires. So do not make it valid for too long.) If the key of the **root** is stolen, you must go to every single computer and exchange the trust there.

**Every link must be valid today.** A server certificate that is valid longer than its CA dies together with the CA. So renew the CA early, and never sign beyond its end.

**In a company:** how does a certificate come to 2000 laptops? In a Windows domain, by group policy (*auto-enrolment* with AD CS, Active Directory Certificate Services, the CA of Windows). For phones and laptops everywhere, by the management system (**MDM**, mobile device management, for example Intune) with **SCEP** (Simple Certificate Enrollment Protocol) or its newer successor **EST** (Enrollment over Secure Transport): with both, a device asks the CA for its certificate by itself. For servers, with ACME. In all cases, the private key is made **on the device** and never leaves it. The key of the CA itself lies in an **HSM** (hardware security module), a box from which nobody can copy a key.

**The key works inside the box.** In an HSM or a smart card, the key **signs** inside, and only the result comes out. So a copy of the disk is worthless for a thief.

**How does the CA know that a new device is real?** With SCEP and EST, the first request needs a proof: a password that is valid only once, a certificate that the maker built in, or an administrator who agrees. For a renewal, the device shows its old certificate, and it runs by itself. The device checks the CA, too, by its fingerprint.

**Two pairs of keys for one person.** The company may keep a copy of the key for **decrypting** (**key escrow**), so that old mails stay readable when somebody leaves. But nobody may copy the key for **signing**. Otherwise a signature no longer proves who signed (**non-repudiation**).

### ACME: certificates without humans

**Let's Encrypt** gives certificates for free, by a program. The language is called **ACME**. The question is only: **does this domain belong to you?**

```mermaid
sequenceDiagram
  participant S as your server (certbot)
  participant CA as Let's Encrypt
  S->>CA: I want a certificate for www.shop.example
  CA->>S: Prove it: put this text at<br/>/.well-known/acme-challenge/W0ie...
  Note over S: writes the file
  S->>CA: ready
  CA->>S: GET http://www.shop.example/.well-known/acme-challenge/W0ie...<br/>from several places in the world
  Note over CA: right text = he controls the name
  S->>CA: here is my CSR
  CA->>S: certificate
```

| Way | Proof | Good for | Needs |
| --- | --- | --- | --- |
| **HTTP-01** | A file on the web server | Normal web servers | **Port 80 open from the internet** |
| **DNS-01** | A TXT record `_acme-challenge.shop.example` | **Wildcards**, internal servers, many servers | Access to the DNS by a program (API key) |
| TLS-ALPN-01 | A special certificate on port 443 | Load balancers | Port 443 |

With certbot and the way "webroot" (certbot only writes the file, your web server delivers it):

```console
$ sudo certbot certonly --webroot -w /run/netlab/site -d www.shop.example --agree-tos ...
Requesting a certificate for www.shop.example

Successfully received certificate.
Certificate is saved at: /tmp/le/live/www.shop.example/fullchain.pem
Key is saved at:         /tmp/le/live/www.shop.example/privkey.pem
This certificate expires on 2027-03-23.
These files will be updated when the certificate renews.
Certbot has set up a scheduled task to automatically renew this certificate in the background.
```

`--agree-tos`: I accept the terms of the CA. The dots stand for `--email` with your address, as a contact. Without these two, certbot asks you. **Let's Encrypt has sent no warnings before the end since June 2025.** So you need your own monitoring.

`certonly`: only get it, do not change the web server. `-w`: the folder of the page. `-d`: the name (several `-d` are possible). (In our test, we used other folders with `--config-dir` and the test server with `--server`. Normally, the files are in `/etc/letsencrypt/live/NAME/`.)

In the log of the web server, you see the authority coming. The real one comes from several places too, so do not limit it by address:

```console
10.1.0.10 - - [23/Dec/2026:09:12:37 +0000] "GET /.well-known/acme-challenge/W0ieYHR-Kgp6-... HTTP/1.1" 200 87 "-" "LetsEncrypt-Pebble-VA (linux; amd64)"
```

**Four files:** `cert.pem` only the certificate, `chain.pem` only the intermediate, **`fullchain.pem`** both (use this one), `privkey.pem` the key.

**Renewal.** The package installs a systemd timer. Twice a day, it runs `certbot renew`. This looks at all certificates and does something only if one is near its end:

```console
$ sudo certbot renew
Processing /tmp/le/renewal/www.shop.example.conf
Certificate not yet due for renewal
```

**The trap: the web server does not notice.** It has the old certificate in its memory. The file is new, but the users see the old one until it expires. So you need a **deploy hook**: a program that runs after every success.

```bash
sudo tee /etc/letsencrypt/renewal-hooks/deploy/reload-nginx <<'END'
#!/bin/sh
systemctl reload nginx
END
sudo chmod +x /etc/letsencrypt/renewal-hooks/deploy/reload-nginx
```

In our test, a hook with `echo "new certificate for $RENEWED_DOMAINS in $RENEWED_LINEAGE"` wrote: `new certificate for www.shop.example in /tmp/le/live/www.shop.example`. certbot gives these two variables: the names and the folder. Or for one certificate only: `--deploy-hook "systemctl reload nginx"`.

**Test it, before you need it:** `sudo certbot renew --dry-run` goes the whole way with a test authority. (Hooks in the folder do not run in this test.) And use `--staging` for your first tries. The real authority has limits, for example for the number of failed tries per hour.

Other programs: **Caddy** and **Traefik** can do it themselves, `cert-manager` in Kubernetes, `acme.sh`, `lego`.

**Lifetimes are getting shorter.** Public certificates may be valid for 200 days at most since March 2026, 100 days from March 2027, and 47 days from March 2029. Who still renews by hand has a problem soon. Why?

- **A stolen or wrongly issued key** is useful only for a short time. Locking it hardly works (see below).
- It is checked **more often** whether the domain still belongs to you.
- Old methods disappear faster.

### Certificate Transparency

All public certificates stand in public logs. On crt.sh, you find every certificate that was ever issued for your domain. Good: you notice if somebody else gets one. Bad: `secret-project.shop.example` is not secret any more. With a **CAA record** in DNS, you say who may issue: `0 issue "letsencrypt.org"`.

**Pinning:** a program accepts only **one** certain key, stored inside it, and not every trusted CA. Browsers tried this for web pages and gave it up: one lost key, and all visitors were locked out for months. **Apps on the phone** still do it, because the maker controls both sides. For you it means: such an app stops working behind a proxy with TLS inspection. Make an exception for it.

### Mutual TLS: the user has a certificate too

```scene
title Normally, only the server shows a passport. Here, both do
a server 5,0.5 "Program A"
b server 95,0.5 "Program B"
a == b
a>b "my passport" blue
b>a "my passport" green
```

Normally, only the server shows an identity card. With **mTLS** (mutual TLS), the client must too. Instead of a password, a key. For programs among themselves, VPNs, devices.

```text
server {
  listen 443 ssl;
  server_name api.shop.example;
  ssl_certificate         api.chain.pem;
  ssl_certificate_key     api.key;
  ssl_client_certificate  ca-chain.pem;
  ssl_verify_client       on;
  ssl_verify_depth        2;
  ssl_crl                 all.crl;
}
```

- `ssl_client_certificate`: which CA may issue the cards of the **users**. The server checks each card against this CA, exactly as your browser checks a server.
- `ssl_verify_client on`: without a valid card, you do not get in. `optional` lets the application decide.
- `ssl_verify_depth 2`: up to two authorities between.
- `ssl_crl`: the list of locked cards.

```console
$ curl -s -i https://api.shop.example/
HTTP/1.1 400 Bad Request
<center>No required SSL certificate was sent</center>

$ curl --cert anna.pem --key anna.key https://api.shop.example/
hello CN=anna
```

(Shortened.) The server knows the name from the certificate and did not need a password. **But a valid card is not yet a permission.** The application must still decide what "anna" may do.

**And with a load balancer in front?** If it ends the TLS, the server behind it never sees the certificate of Anna. Two ways: the balancer passes TLS through without opening it. Or it checks the certificate itself and writes the name into a header. Then it must **delete** such a header if it comes from outside, and the application must believe it only from the balancer.

### Lock a certificate: revocation

Ben has left the company, or his laptop was stolen. His certificate is still valid for 80 days.

| Way | How | Problem |
| --- | --- | --- |
| **CRL** (certificate revocation list) | The CA publishes a signed list of serial numbers | Becomes long, must be fetched regularly |
| **OCSP** | The client asks the CA: "Is number X still good?" | Slow, and the CA sees who visits what. Let's Encrypt has switched it off in 2025 |
| **OCSP stapling** | The server fetches the answer and sends it along | |
| **Short lifetime** | Some days or hours. Then no lock is needed | Needs automation |

**The hole:** if the OCSP server does not answer, browsers simply go on (*soft fail*). So an attacker with a stolen certificate only has to block this question. *Must-staple* is a mark in the certificate: "without a fresh proof from the server, don't trust me".

Browsers hardly check locks for normal pages (they use an own compressed list). For **your own** mTLS, the CRL works well, because you control the server:

```console
$ openssl ca -config ca.cnf -revoke ben.pem
Revoking Certificate 4F9D30E55D836FAD305391CD53DFAC05ADBE53E6.
Database updated
$ openssl ca -config ca.cnf -gencrl -out inter.crl
$ openssl crl -in inter.crl -noout -text
        Issuer: O=Lab, CN=Lab Intermediate CA
        Last Update: Dec 23 09:06:38 2026 GMT
        Next Update: Jan 22 09:06:38 2027 GMT
Revoked Certificates:
    Serial Number: 4F9D30E55D836FAD305391CD53DFAC05ADBE53E6
        Revocation Date: Dec 23 09:06:37 2026 GMT
```

`openssl ca` is a small CA with a memory. What it needs stands in the file `ca.cnf` (`-config`). This is the one of our lab:

```ini
[ca]
default_ca = lab
[lab]
database = /run/netlab/pki/index.txt
certificate = /run/netlab/pki/inter.pem
private_key = /run/netlab/pki/inter.key
default_md = sha256
default_crl_days = 30
```

`database` is a plain text file with the list of locked numbers (at the beginning empty: `touch index.txt`). `-revoke FILE` puts the number of this certificate in. That alone changes nothing for others. `-gencrl` makes the **signed list** from it, valid for 30 days. The server must get this list.

(Shortened.) After `nginx` has loaded the new list, Ben gets 400, and the log says `client SSL certificate verify error: (23:certificate revoked)`. **Careful:** a CRL also has an end (Next Update). If you forget to renew it, **all** users are locked out.

**Where do the clients find the list?** In a real own authority, you publish it at a web address, and each certificate carries this address inside (*CRL Distribution Point*). All who check must always reach it: the VPN gateway, the RADIUS server, the web servers. If the server with the list is down or the list is too old, strict clients refuse **everybody**.

## Worked example

**Problem:** "The app of our customers shows 'connection not secure' since this morning. In the browser, the page is fine."

1. Browser good, program bad: think of the chain. Or of the time.
2. ```text
   openssl s_client -connect www.shop.example:443 -servername www.shop.example </dev/null
   ```

   At the top: `verify error:num=20:unable to get local issuer certificate`. Under "Certificate chain" stands only number 0.
3. What happened this morning? The certificate was renewed. The colleague copied `cert.pem` by hand, not `fullchain.pem`.
4. **Repair:** `ssl_certificate .../fullchain.pem`, then `nginx -t` (test the configuration) and `systemctl reload nginx`.
5. Now the chain shows 0 and 1, and `Verify return code: 0 (ok)`.
6. **Prevention:** no copying by hand (certbot with hook), a check from outside every hour with a program that behaves like the app, and an alarm at 14 days before the end.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

```mermaid
flowchart LR
  client["client 10.1.0.10<br/>trusts only the Lab Root CA"] --- r1 --- web["web 10.2.0.80<br/>www.shop.example<br/>api.shop.example (mTLS)"]
```

1. `sudo ./28-certificates/setup.sh`. All files are in `/run/netlab/pki`.
2. `sudo openssl x509 -in /run/netlab/pki/www.pem -noout -text`. Read each field. The same with `root.pem`: what is different at Issuer, Subject and Basic Constraints?
3. **The chain on the line:** `on client openssl s_client -connect www.shop.example:443 -servername www.shop.example </dev/null`. Find "Certificate chain" (`s:` subject, `i:` issuer) and "Verify return code".
4. **Verify:** both `openssl verify` commands from above, with the full paths.
5. **mTLS:** `on client curl https://api.shop.example/`, then with `--cert /run/netlab/pki/anna.pem --key /run/netlab/pki/anna.key`.
6. **Lock Ben:**

   ```text
   cd /run/netlab/pki
   sudo openssl ca -config ca.cnf -revoke ben.pem
   sudo openssl ca -config ca.cnf -gencrl -out inter.crl
   cat inter.crl root.crl | sudo tee all.crl > /dev/null
   sudo systemctl kill -s HUP netlab-nginx
   ```

   Then try as Ben and as Anna. Look at `/run/netlab/error.log`. Why does the list of the root go in, too? nginx checks **every step** of the chain: is Ben locked (list of the intermediate)? Is the intermediate locked (list of the root)? If one list is missing, it refuses **everybody**.
7. **A page in the internet:** `openssl s_client -connect example.com:443 -servername example.com </dev/null | openssl x509 -noout -subject -issuer -dates`. How long is it valid?
8. `cd -`, then `sudo ./28-certificates/teardown.sh`

## Exercises

**Recall**

1. What does the CA sign, and with which key?
2. Why does the server send the intermediate, but not the root?
3. Which field do browsers compare with the name?

**Apply**

4. Which names does a certificate for `*.corp.example` cover: `corp.example`, `mail.corp.example`, `a.mail.corp.example`?
5. Write one command that prints only the end date of the certificate of `example.org` on port 443.
6. In the lab, issue a certificate for `status.shop.example` with 10 days. (`sudo bash -c '. ./lib.sh; . ./pki.sh; issue status status.shop.example DNS:status.shop.example serverAuth -days 10'`.) Check it with `openssl verify`.

**Troubleshoot**

7. certbot says "Timeout during connect (likely firewall problem)". What do you check?
8. The file on the disk is valid until March, but the browser shows a certificate until tomorrow. Why?
9. All mTLS users are locked out at the same minute, although nobody was locked. What do you look at?

**Design**

10. 30 internal services without access from the internet need certificates that every browser trusts. How?
11. How do you find all certificates of your company?
12. Own CA or Let's Encrypt for the VPN of the employees? Why?

<details>
<summary>Solutions</summary>

1. The data of the certificate (name, public key, dates, rights), with its own private key.
2. The client has the root already, and must have it: a root that somebody sends proves nothing. It does not have the intermediate.
3. Subject Alternative Name.
4. Only `mail.corp.example`.
5. `openssl s_client -connect example.org:443 -servername example.org </dev/null 2>/dev/null | openssl x509 -noout -enddate`.
6. `openssl verify -CAfile /run/netlab/pki/root.pem -untrusted /run/netlab/pki/inter.pem /run/netlab/pki/status.pem` says OK.
7. Port 80 from outside (firewall, port forwarding), A **and AAAA** records: does the name lead to this server, also over IPv6?
8. The web server has not loaded it again. The deploy hook is missing. `systemctl reload nginx`.
9. The CRL has expired (Next Update), or an intermediate certificate has.
10. DNS-01 with Let's Encrypt: only the public DNS is needed, no access from outside. A wildcard or one certificate for each.
11. Certificate Transparency (crt.sh) for public ones, a scan of the own network on all TLS ports, lists from clouds and Kubernetes. Then central monitoring.
12. An own CA. You decide who gets a client certificate, and you can lock it. A public CA would let everybody in the world in who has a certificate from there.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./28-certificates/break.sh`. It prints two commands.

**What the users report:** (1) A partner: "Our program does not trust https://www.shop.example/ any more." (2) Anna: "The interface does not let me in: 400 Bad Request."

<details>
<summary>Solution</summary>

1. `on client curl https://www.shop.example/`: `unable to get local issuer certificate`. `openssl s_client` shows only entry 0 in the chain. In `/run/netlab/nginx.conf` stands `ssl_certificate .../www.pem`. Set it to `www.chain.pem`, then HUP.
2. `/run/netlab/error.log`: `client SSL certificate verify error: (10:certificate has expired)`. `sudo openssl x509 -in /run/netlab/pki/anna.pem -noout -dates`: `notAfter=Jan  1 00:00:00 2026 GMT`. Anna needs a new one:

   ```text
   sudo bash -c '. ./lib.sh; . ./pki.sh; issue anna anna email:anna@shop.example clientAuth'
   ```

   Now `curl` with her certificate says `hello CN=anna`.

The answer 400 told the client nothing about the reason. The log of the server did. Look there first with mTLS.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A page works in the browser, but curl says "unable to get local issuer certificate". What is missing?
- The root on the server
+ The intermediate certificate, which the server should send
- The private key
! Use fullchain.pem.

? Which part of a certificate is secret?
+ None. Only the private key is secret, and it is not in the certificate
- The public key
- The serial number
! Everybody may see a certificate.

? In which field do browsers look for the name? Type the abbreviation.
~ san
! Subject Alternative Name.

? Which ACME way do you need for a wildcard certificate?
- HTTP-01
+ DNS-01
- TLS-ALPN-01
! With a TXT record.

? certbot has renewed, but users still see the old certificate. What is missing?
- A new domain
+ A deploy hook that reloads the web server
- An open port 25
! The server keeps the old one in memory.

? Which file do you send to a CA to get a certificate? Type the abbreviation.
~ csr
! Certificate signing request. Never the key.

? What does mutual TLS add?
- Double encryption
+ The client also proves who it is with a certificate
- Two servers
! Useful between programs.

? Which list contains locked certificates? Type the abbreviation.
~ crl
! Certificate revocation list.

? Does `*.shop.example` cover `shop.example`?
- Yes
+ No
- Only with HTTP/2
! The star stands for exactly one part.

? What does a CAA record in DNS say?
- Where the certificate is stored
+ Which authorities may issue certificates for the domain
- When it expires
! For example `0 issue "letsencrypt.org"`.
```

## Common mistakes

- **Only `cert.pem` in the web server.**
- **Renewed but not reloaded.**
- **An alarm only by mail to a colleague who has left.**
- **Private keys sent by mail.** The CSR exists so that the key stays where it is.
- **Closing port 80 "for security"** and then wondering that HTTP-01 fails. Leave it open and redirect.
- **A CA certificate for clients that is too general** (all public roots) with mTLS.

## In production

- **Kubernetes:** cert-manager gets and renews certificates and puts them into Secrets. The Ingress loads them itself.
- **Clouds:** ACM (AWS), Google-managed certificates, App Service certificates (Azure). The key stays with the provider.
- **Service mesh:** certificates with a life of 24 hours or less, for every Pod, automatically. The standard for the names is SPIFFE.
- **Monitoring:** `blackbox_exporter` (Prometheus) gives the end date as a value. Check the **address in use**, not the file.

## Oral questions

1. *How does your browser know that it is really the bank?* Strong answer: SAN, chain to an installed root, dates, proof of the private key. ([Mental model](#mental-model), [The chain](#the-chain-and-the-most-frequent-fault))
2. *Explain ACME. HTTP-01 or DNS-01?* Strong answer: proof of control, port 80 against DNS API, wildcards, internal servers. ([ACME](#acme-certificates-without-humans))
3. *How do you make sure that no certificate ever expires?* Strong answer: automation, hook, dry run, monitoring from outside, list. ([ACME](#acme-certificates-without-humans))
4. *What is mTLS, and what does it not solve?* Strong answer: both sides, no password, not a permission, revocation. ([Mutual TLS](#mutual-tls-the-user-has-a-certificate-too))
5. *A private key was stolen. What do you do?* Strong answer: new key and certificate, revoke, CRL or short life, search for the cause, why forward secrecy helps. ([Lock a certificate](#lock-a-certificate-revocation))

## Cheat sheet

| Task | Command |
| --- | --- |
| Read a file | `openssl x509 -in F -noout -text` |
| Only the important | `openssl x509 -in F -noout -subject -issuer -dates -ext subjectAltName` |
| From a server | `openssl s_client -connect H:443 -servername H -showcerts </dev/null` |
| Check the chain | `openssl verify -CAfile ROOT -untrusted INTER CERT` |
| Do key and certificate fit? | Compare `openssl x509 -in CERT -noout -pubkey` with `openssl pkey -in KEY -pubout` |
| Read a CSR | `openssl req -in F -noout -text` |
| Test the renewal | `certbot renew --dry-run` |
| With a client certificate | `curl --cert C --key K URL` |

**nginx does not start and says `key values mismatch`?** Certificate and private key are not a pair. Mostly, somebody made a new key, but the old file is still in the configuration. Or the wrong certificate stands **first** in the chain file.

## Primary sources

- [RFC 5280: certificates and CRLs](https://www.rfc-editor.org/rfc/rfc5280), [RFC 8555: ACME](https://www.rfc-editor.org/rfc/rfc8555), [RFC 8659: CAA](https://www.rfc-editor.org/rfc/rfc8659)
- [Let's Encrypt documentation](https://letsencrypt.org/docs/), [certbot documentation](https://eff-certbot.readthedocs.io/), [Pebble](https://github.com/letsencrypt/pebble)
- [nginx: ssl module](https://nginx.org/en/docs/http/ngx_http_ssl_module.html), [CA/Browser Forum: rules](https://cabforum.org/working-groups/server/baseline-requirements/documents/)

```next
You can read a certificate, close a broken chain, and nobody will call you at midnight.
The shop is in the newspaper. Instead of 50 people, 5000 come at the same time, and the server gives up. You put a second one next to it. But the name points to **one** address. Who decides which of the two gets the next customer?
/networking/29-load-balancing/ | Load balancing
```
