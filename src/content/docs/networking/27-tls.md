---
title: TLS
description: Encryption explained simply, symmetric and asymmetric keys, hashes and signatures, the TLS 1.3 handshake, SNI, ALPN, forward secrecy, and faults.
sidebar:
  label: TLS
  order: 27
---

*Tested on Ubuntu 26.04.1 LTS with OpenSSL 3.5.5, curl 8.18, nginx 1.28.3 and tshark.*

```story
A guest at table five has a laptop, and on the screen run lines of text. You recognise them: it is the page that the woman at table two is reading. Her browser shows no lock.
Now she opens a shop and wants to log in. "Can he read her password, too?" asks Mira quietly. A small lock appears in the browser of table two. On the screen at table five stand only meaningless characters. "No. And I will show you why."
```

```guess
? You and a stranger shout across a full square. Everybody hears every word. Can you agree on a secret that nobody else knows?
- Impossible
+ Yes, with a trick from mathematics
! It sounds like magic, and it was discovered only in the 1970s. You will understand the trick with three pots of paint.
```

## The basics first

### Three questions about every connection

You want to log in at your bank. You need three things at the same time:

```cards
lock | Nobody can read along | **Encryption.** The letter lies in a locked box.
list | Nobody can change anything | **Integrity.** If somebody breaks the seal, I notice it.
passport | It really is my bank | **Identity.** Show me your passport.
```

**TLS** does all three. The lock in the browser and the `s` in `https` mean: TLS is on.

The third question is forgotten most often. A perfectly encrypted line to a **thief** is worth nothing.

### Two kinds of keys

**One key for both.** You lock a box with a key, and your friend opens it with a copy of the same key. Simple and very fast. But how does the copy get to your friend, without anybody stealing it on the way?

**A pair of keys.** Here is a stranger idea: a lock that anybody can snap shut, but only one key can open it.

```scene
title Give away the open lock, and keep the key
y laptop 5,0.5 "You"
b server 95,0.5 "Bank"
y -- b
step The bank sends an **open padlock** to everybody who wants one. It is not secret. This is the **public key**. | b>y "an open padlock" green | hi b
step You put your message into a box and snap the lock shut. Now not even you can open it any more. | y>b "locked box" | hi y
step Only the bank has the key for this lock: the **private key**. It never leaves the bank. | | hi b
```

The pair of keys is slow, and the single key is fast. So TLS uses both: with the help of the slow method, both sides agree on a common fast key, and then they use only this one.

### The trick with the paint

How do two people get the same secret if everybody listens? With paint:

```scene
title Everybody may see the mixed pots. Nobody can unmix them
a person 5,0.6 "You" "secret: red" red
x bad 50,1.6 "Listener"
b server 95,0.6 "Bank" "secret: blue"
a -- b
step Both agree **aloud** on a common colour: yellow. The listener hears it. | a>b "we take yellow" orange | hi x
step You mix yellow with your secret red. It becomes orange. You send the **mixture**. | a>b "orange pot" orange | hi a
step The bank mixes yellow with its secret blue. It becomes green. It sends the mixture. | b>a "green pot" green | hi b
step You add your red to the green pot. The bank adds its blue to the orange pot. **Both now have the same brown.** | | hi a,b
step The listener has yellow, orange and green. But he cannot take the red out of the orange. He never gets the brown. | | hi x
```

The brown is the common secret key. In reality, the paint is made of very large numbers. This is the **Diffie-Hellman** key exchange.

**And what is the padlock of the bank for, if the paint already makes the key?** For the third question: is it really my bank? The paint does not tell you with whom you mixed it. So the pair of keys does another job in TLS today. It also works the other way round: with the **private** key, the bank writes a **signature** under its pot of paint. Everybody can check it with the public key, but only the bank can write it. Paint for the secret, signature for the passport.

### The passport

Now you have a secret with **somebody**. But is it the bank? So the server shows a passport, the **certificate**. In it stands its name, and it is signed by an office that your browser trusts. How this works is so important that it gets [its own page](/networking/28-certificates/).

### All together

```boxes
title What happens in the few milliseconds before the lock appears
row
seg Hello | which methods can you use? | blue
seg Mix paint | a common secret | purple
seg Passport | who are you? | green
seg Locked | now everything is encrypted | orange
```

```guess
? What can the guest at table five still see, although everything is encrypted?
- Nothing at all
+ With which server you talk, when, and how much. But not what
- Your password
! He sees the envelope: the addresses, and usually also the name of the website. He does not see the letter.
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Certificates](/networking/28-certificates/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

You sit in a café and log in at your bank over the free Wi-Fi. The owner of the café, the provider, and three routers in between carry every byte. Why can they not read your password? Why can they not pretend to be the bank?

The answer is **TLS** (Transport Layer Security). It is the S in HTTPS. It also protects mail, VPNs, databases and the talk between programs. If it breaks, nothing works any more, and the error messages are famous for being unclear. After this page, you can read them.

## Objectives

After this page you can:

- explain symmetric and asymmetric encryption, hashes and signatures with simple pictures
- describe the TLS 1.3 handshake step by step, and what is different in 1.2
- explain forward secrecy, SNI, ALPN and session resumption
- read `openssl s_client` and `curl -v`
- find the four typical TLS faults: version, name, trust, time

## Prerequisites

- [TCP and UDP](/networking/18-tcp-and-udp/)
- [HTTP](/networking/26-http/)

## Mental model

TLS gives you three things. Remember them as three questions:

| Question | Name | Picture |
| --- | --- | --- |
| Can somebody **read** it? | **Confidentiality** | A locked box |
| Did somebody **change** it? | **Integrity** | A seal |
| Am I talking to **the right one**? | **Authentication** | An identity card |

How do two strangers get the same key, if everybody listens? Imagine **mixing colours**:

1. Both agree publicly on yellow.
2. You secretly choose red and mix: orange. The bank secretly chooses blue and mixes: green.
3. You exchange orange and green. Everybody can see them.
4. You put your red into the green. The bank puts its blue into the orange. **Both now have the same brown.** A listener has yellow, orange and green, but he cannot unmix colours.

This is the **Diffie-Hellman key exchange**. The brown is the key for the box.

```mermaid
sequenceDiagram
  participant C as you
  participant S as bank
  Note over C,S: public: yellow
  C->>S: orange (yellow + my secret red)
  S->>C: green (yellow + my secret blue)
  Note over C: green + red = brown
  Note over S: orange + blue = brown
  Note over C,S: Same key. It was never sent.
```

## In depth

### The four tools

**1. Symmetric encryption: one key for both.** The same key locks and unlocks. Very fast. Today: **AES** (128 or 256 bits) and **ChaCha20**. Old and broken: DES, 3DES, RC4. The problem: how do both get the key?

**Which of the two is faster?** AES is very fast if the processor has special commands for it (**AES-NI**). Without them, for example on cheap phones, ChaCha20 is faster. So a good server lets the client choose between ciphers that are equally strong.

**2. Asymmetric encryption: a pair of keys.** What one key does, only the other one can undo. The **private** key stays secret. The **public** key may be known to everybody. Slow, so only for small things. **RSA** (2048 bits or more), **ECDSA**, **Ed25519** (elliptic curves: much shorter keys with the same strength).

**How long must a key be?** You cannot compare the numbers of different methods. A key of 256 bits with elliptic curves is about as strong as RSA with 3072 bits, or AES with 128. That is why ECDSA certificates are so small and quick.

**The colour trick with numbers** (Diffie-Hellman). Everybody knows p = 23 and g = 5. *mod 23* means: the rest after dividing by 23.

| | Anna | Ben |
| --- | --- | --- |
| Secret | 6 | 15 |
| Sends | 5⁶ mod 23 = **8** | 5¹⁵ mod 23 = **19** |
| Calculates | 19⁶ mod 23 = **2** | 8¹⁵ mod 23 = **2** |

Both have 2. The listener knows 23, 5, 8 and 19, but not 6 or 15. With real numbers of hundreds of digits, he cannot find them.

**3. Hash: a fingerprint.** Any data becomes a short number of fixed length. A tiny change makes a completely different number. You cannot go back.

**Why can nobody turn it back?** Because most of the data is thrown away. A film of 4 GB also becomes only 256 bits. So very many inputs have the same hash, and the function mixes so well that nobody can calculate one of them. You can only **guess**, calculate, and compare.

**Hash and passwords:** a server must never store passwords, only something made from them. But SHA-256 is **too fast**: a thief of the database tries billions of words per second. So there are special **slow** functions: **bcrypt, scrypt, Argon2**. In addition, each user gets a random addition, the **salt**. Then two people with the same password have different entries, and ready-made tables (*rainbow tables*) are useless. Encrypting is no solution: whoever has the key reads all.

```console
$ sha256sum m.txt
5a98b71c6d0c8ff56b6e1bd271fa35b8f2860a81629fa4e6df5dee6872c4a687  m.txt
$ sha256sum m2.txt
33229458b1ad03e265f1a1ca10b8b983c0e2349a7f742ef8115b33c32bf848a9  m2.txt
```

The files contain "pay anna 100" and "pay anna 900". One character is different. Today: **SHA-256**, SHA-3. Broken: MD5, SHA-1. A hash with a key is called **HMAC**: only who has the key can make it.

**4. Signature: hash + private key.** I make a fingerprint and lock it with my **private** key. Everybody can check it with my **public** key. So it is proved: it comes from me, and nobody changed it.

```console
$ openssl pkeyutl -sign -inkey k.pem -rawin -in m.txt -out m.sig
$ openssl pkeyutl -verify -pubin -inkey p.pem -rawin -in m.txt -sigfile m.sig
Signature Verified Successfully
$ openssl pkeyutl -verify -pubin -inkey p.pem -rawin -in m2.txt -sigfile m.sig
Signature Verification Failure
```

`-inkey` the key (k.pem private, p.pem public), `-pubin` this is a public one, `-rawin` make the hash yourself, `-in` the file, `-sigfile` the signature.

| I want to | I use |
| --- | --- |
| Send a secret **to** somebody | **His public** key |
| Prove that something is **from me** | **My private** key |

**TLS uses all four:** key exchange and signature (asymmetric) at the beginning, for a few milliseconds. Then everything else with a fast symmetric key. This mixture is called **hybrid**.

### The handshake of TLS 1.3

```mermaid
sequenceDiagram
  participant C as client
  participant S as server
  C->>S: Client Hello: versions, ciphers, my key part, name (SNI), h2? (ALPN)
  Note over S: calculates the common key
  S->>C: Server Hello: chosen cipher, my key part
  Note over C,S: from here on, everything is encrypted
  S->>C: Certificate (identity card)
  S->>C: Certificate Verify (signature over everything so far)
  S->>C: Finished
  Note over C: checks card, signature, name, date
  C->>S: Finished
  C->>S: GET / ...
```

**One round trip**, then the data flow. With TCP before it, two in total.

- **Client Hello:** "I can do these versions and ciphers. Here is already my half of the key (key share)."

  If the server cannot use this kind of key share, it answers *Hello Retry Request*: "please again, with this group". That costs one more round trip.
- **Server Hello:** "We take this one. Here is my half."
- **Certificate:** "I am www.shop.example, and this authority confirms it."
- **Certificate Verify:** why is this needed? A certificate is **public**. Everybody can copy it. The server must prove that it has the **private key** that belongs to it: it signs the conversation so far.
- **Finished:** a check value over the whole handshake. If somebody changed anything on the way, it does not fit.

On the line, we see only this:

```console
$ tshark -n -r - < tls13.pcap
    4   0.111666    10.1.0.10 -> 10.2.0.80    TLSv1.2 1643 Client Hello (SNI=blog.shop.example)
    6   0.215838    10.2.0.80 -> 10.1.0.10    TLSv1.3 2468 Server Hello, Change Cipher Spec, Application Data, Application Data, Application Data, Application Data
    8   0.329579    10.1.0.10 -> 10.2.0.80    TLSv1.3 146 Change Cipher Spec, Application Data
   14   0.355471    10.1.0.10 -> 10.2.0.80    TLSv1.3 194 Application Data
```

(Without the TCP lines.) After Server Hello, everything is called "Application Data", even the certificate. A listener sees only the name of the page and the amount of data. "Change Cipher Spec" is only there so that old devices in between are not confused. For the same reason, the first packet says TLSv1.2.

**TLS 1.2** needs two round trips, and the certificate is readable:

```console
    4   0.078901    10.1.0.10 -> 10.2.0.80    TLSv1 297 Client Hello (SNI=blog.shop.example)
    6   0.091303    10.2.0.80 -> 10.1.0.10    TLSv1.2 1249 Server Hello, Certificate, Server Key Exchange, Server Hello Done
    8   0.187612    10.1.0.10 -> 10.2.0.80    TLSv1.2 159 Client Key Exchange, Change Cipher Spec, Encrypted Handshake Message
    9   0.207977    10.2.0.80 -> 10.1.0.10    TLSv1.2 117 Change Cipher Spec, Encrypted Handshake Message
   13   0.230120    10.1.0.10 -> 10.2.0.80    TLSv1.2 201 Application Data
```

(The first packet says TLSv1 only for old devices, the same trick as above. The version that counts is in the answer.) What happens, and why **two** round trips?

| Packet | Message | Meaning |
| --- | --- | --- |
| 4 | Client Hello | "I can do these ciphers." **No** key share yet |
| 6 | Server Hello, Certificate | "We take this one. This is me" |
| 6 | **Server Key Exchange** | Only now the half of the server, signed with its private key |
| 6 | Server Hello Done | "Your turn" |
| 8 | **Client Key Exchange** | The half of the client |
| 8 | Change Cipher Spec, Encrypted Handshake Message | "From now on encrypted", and the check value (Finished) |
| 9 | The same from the server | Ready |
| 13 | Application Data | Only now the first request |

In 1.3, the client **guesses** and sends its half at once. That saves one round trip.

| Version | Year | Today |
| --- | --- | --- |
| SSL 2, SSL 3 | 1995, 1996 | Broken. Forbidden |
| TLS 1.0, 1.1 | 1999, 2006 | Old. Switched off |
| **TLS 1.2** | 2008 | Good, if well configured |
| **TLS 1.3** | 2018 | Best: faster, only good methods, more is hidden |

**Why switch the old ones off, if every browser prefers 1.3?** An attacker in the middle can disturb the first messages, until both sides try something older and weaker. This is a **downgrade attack**. What the server does not know, nobody can force.

People still say "SSL" and "SSL certificate" and mean TLS.

### Read a cipher suite

```text
TLS 1.2:  ECDHE-ECDSA-AES256-GCM-SHA384
            |     |      |    |    |
       exchange  signature  encryption  mode   hash

TLS 1.3:  TLS_AES_256_GCM_SHA384     group: X25519MLKEM768
```

- **ECDHE:** key exchange by the colour trick with elliptic curves. **E = ephemeral**: new secret colours for every connection.
- **ECDSA** or RSA: how the server signs, given by the kind of its certificate.
  A server can hold **two** certificates at the same time, one RSA for old clients and one ECDSA for new ones, and picks what the client can do.
- **AES256-GCM:** encryption with 256 bits. **GCM** encrypts and seals in one step (**AEAD**). The older CBC has weaknesses. With CBC, the seal was a separate step, and small mistakes in the order let attackers read data (*padding oracle*). GCM has one hard rule, too: for each packet a new number (**nonce**). The same nonce twice with the same key opens the content.
- **SHA384:** hash for deriving the keys.
- In TLS 1.3, exchange and signature are chosen separately, so the name is shorter.
- **X25519MLKEM768:** a mixture of an elliptic curve and **ML-KEM**, a method that is also safe against **quantum computers**. Why today? An attacker could record now and decrypt in 15 years ("harvest now, decrypt later").
  This makes the first message (Client Hello) too big for one packet. Some old firewalls drop it then, and the page does not open in new browsers. More in [One request, packet by packet](/networking/44-one-request/).

**Forward secrecy** (perfect forward secrecy, PFS): the attacker records everything and steals the private key of the server next year. With ECDHE, he still cannot read the old recordings, because the secret colours were thrown away. In the old RSA key exchange, the key was sent encrypted with the public key. Then one stolen key opened everything. TLS 1.3 has **only** forward secrecy.

### Decrypt your own test traffic

If the private key of the server does not help, how do you look into your **own** traffic for a test? The client writes its secrets into a file. curl, Firefox and Chrome do this if the variable `SSLKEYLOGFILE` is set:

```bash
SSLKEYLOGFILE=/tmp/keys.log curl -s https://blog.shop.example/
```

```console
$ cut -c1-60 /tmp/keys.log
SERVER_HANDSHAKE_TRAFFIC_SECRET 5be48a72512a169bd79787022e5a
EXPORTER_SECRET 5be48a72512a169bd79787022e5a9b826e823e8f24e4
SERVER_TRAFFIC_SECRET_0 5be48a72512a169bd79787022e5a9b826e82
CLIENT_HANDSHAKE_TRAFFIC_SECRET 5be48a72512a169bd79787022e5a
CLIENT_TRAFFIC_SECRET_0 5be48a72512a169bd79787022e5a9b826e82
```

(We cut the lines after 60 characters.) First the kind of secret, then the number of this connection (the same in all lines), then the secret itself. One for each direction, for the handshake and for the data. (`EXPORTER_SECRET` is an extra one, from which programs can make further keys. You do not need it here.)

With this file, `tshark` opens the recording of the same connection. `-o` sets an option, `-Y http2` shows only HTTP/2:

```console
$ tshark -n -o tls.keylog_file:/tmp/keys.log -Y http2 -r - < /tmp/k.pcap
   15   0.443818    10.2.0.80 -> 10.1.0.10    HTTP2 252 SETTINGS[0], WINDOW_UPDATE[0], SETTINGS[0], HEADERS[1]: 200 OK
   16   0.448184    10.2.0.80 -> 10.1.0.10    HTTP2 117 DATA[1] (text/html)
```

`SETTINGS`: the two sides tell each other their limits. `WINDOW_UPDATE`: "you may send so much more". `HEADERS` and `DATA`: the answer. The number in brackets is the stream, and 0 is the connection itself.

(Shortened.) Without the file, the same packets are only "Application Data". In Wireshark: *Edit*, *Preferences*, *Protocols*, *TLS*, *(Pre)-Master-Secret log filename*. **Whoever has this file can read everything.** Delete it after the test, and never set the variable permanently.

### SNI: many names on one address

The Host header of HTTP comes only **inside** the encryption. But the server must show a certificate before. Which one? So the client says the name in the Client Hello, readable: **SNI** (Server Name Indication).

With the name:

```console
$ openssl s_client -connect www.shop.example:443 -servername blog.shop.example -brief
Connecting to 10.2.0.80
CONNECTION ESTABLISHED
Protocol version: TLSv1.3
Ciphersuite: TLS_AES_256_GCM_SHA384
Peer certificate: CN=blog.shop.example
Hash used: SHA256
Signature type: ecdsa_secp256r1_sha256
Verification: OK
Negotiated TLS1.3 group: X25519MLKEM768
```

| Line | Meaning |
| --- | --- |
| Peer certificate | The name in the certificate that came |
| Hash used, Signature type | How the server signed in *Certificate Verify*: with SHA256 and an elliptic curve key |
| **Verification** | Do I trust it? `OK`, or the error |
| Negotiated TLS1.3 group | The key exchange, see the last part |

`-connect` where to go, `-servername` which name to send as SNI, `-brief` short output. **These are two different things**, and that is useful for tests: you can ask any address for any name.

Without a name (`-noservername`), the server shows its **default** certificate, in our lab `CN=www.shop.example`. If a user gets a strange foreign certificate, this is often the reason: an old client without SNI, a program that connects by address, or the name is missing in the server configuration.

**Because SNI is readable, your provider knows which pages you visit**, only not what you do there. Firewalls use it for filters. **ECH** (Encrypted Client Hello) hides it. It is slowly spreading.

### ALPN and session resumption

**ALPN:** in the Client Hello, the client also says which protocols it wants: `h2`, `http/1.1`. The server chooses. So no additional round trip is needed for HTTP/2. If somebody in the middle, for example an old TLS proxy, does not know ALPN, both fall back to HTTP/1.1.

**Resumption:** at the end of the handshake, the server gives a **ticket**. At the next visit, the client shows it, and the certificate part is left out. TLS 1.3 can even send data in the first packet (**0-RTT**). Danger: an attacker can record this packet and send it again (**replay**). So only for harmless requests such as GET.

**Behind a load balancer**, a ticket can only be opened by a server that has the same **ticket key**. If each of four servers has its own, only about one visit in four is short. So share this key between all (and change it regularly), or end TLS at the balancer.

**Protect the ticket key.** In TLS 1.2, the ticket contains the secret of the session, locked only with this key. Whoever steals it can open **recorded** sessions, in spite of ECDHE. So use a new one every few hours, at least every day, and destroy the old ones.

### What the client checks

1. **Trust:** does the chain of the certificate lead to an authority that I know? (Next page: [Certificates](/networking/28-certificates/).)
2. **Name:** is the name that I typed in the certificate (field **SAN**)?
3. **Time:** is today between "not before" and "not after"?
4. **Signature:** does the server have the private key?

If one fails, the connection ends. In `curl -v`, you see it all:

```console
* ALPN: curl offers h2,http/1.1
* TLSv1.3 (OUT), TLS handshake, Client hello (1):
* TLSv1.3 (IN), TLS handshake, Server hello (2):
* TLSv1.3 (IN), TLS handshake, Certificate (11):
* TLSv1.3 (IN), TLS handshake, CERT verify (15):
* TLSv1.3 (IN), TLS handshake, Finished (20):
* TLSv1.3 (OUT), TLS handshake, Finished (20):
* SSL connection using TLSv1.3 / TLS_AES_256_GCM_SHA384 / X25519MLKEM768 / id-ecPublicKey
* ALPN: server accepted h2
* Server certificate:
*   subject: CN=www.shop.example
*   start date: Dec 23 09:06:27 2026 GMT
*   expire date: Mar 23 09:06:27 2027 GMT
*   issuer: O=Lab; CN=Lab Intermediate CA
*   subjectAltName: "www.shop.example" matches cert's "www.shop.example"
* SSL certificate verified via OpenSSL.
```

(Shortened.) The numbers in brackets are the types of the handshake messages. The line "SSL connection using": version, cipher, key exchange, kind of the server key.

### Errors and what they mean

| Message | Meaning | Where to look |
| --- | --- | --- |
| `no alternative certificate subject name matches` | Wrong **name** | SAN of the certificate, SNI, wrong server block |
| `unable to get local issuer certificate` | **Trust:** the intermediate certificate is missing, or an own CA | Send the chain; install the root |
| `self-signed certificate` | Signed by itself | |
| `certificate has expired` | **Time** | Renewal; also check the clock of the **client** |
| `tlsv1 alert protocol version`, `no protocols available` | No common **version** | Settings on both sides |
| `handshake failure` | No common cipher, or a client certificate is needed | |
| `wrong version number` | On this port, somebody speaks **no TLS** | You spoke https to an http port, or a proxy in between |
| `connection reset` during the handshake | Often a firewall that reads the SNI | |

**Self-signed:** nobody else vouches for this certificate. The line **is** encrypted, but you don't know **with whom**. It could be an attacker. This is all right for a lab, or for an own device whose certificate you have looked at and installed yourself. Not for a public page: teaching users to click the warning away is the real damage.

**Never "solve" it with `curl -k` or "verify = false".** Then the box is locked, but you do not know who has it. An attacker in the middle (**on-path attack**) can then read everything.

### Where does TLS end?

```scene
title The lock in the browser says nothing about the last part of the way
b laptop 0,0.5 "Browser"
p balancer 50,0.5 "Reverse proxy" "TLS ends here"
s server 100,0.5 "Shop server"
b == p "encrypted"
p -- s "perhaps not"
b>p "locked" green
p>s "open?" red
```

| Model | Way | |
| --- | --- | --- |
| **Termination** (offloading) | Client = TLS = load balancer = readable = server | Simple, one place for certificates. Inside, everybody can read |
| **Re-encryption** (bridging) | TLS to the load balancer, new TLS to the server | Normal in companies with [zero trust](/networking/32-network-defence/) |
| **Passthrough** | The load balancer only passes on TCP | It can look only at the SNI, not at paths |

**STARTTLS** is another way to begin: the connection starts readable on the normal port (SMTP 587, LDAP 389), then one side says "now TLS". Danger: an attacker can remove this word. Better is TLS from the first byte.

**DTLS** is TLS for UDP: for video calls and some VPNs. **QUIC** has TLS 1.3 built in.

### A good server configuration

```text
ssl_protocols TLSv1.2 TLSv1.3;
ssl_certificate     /etc/ssl/www/fullchain.pem;
ssl_certificate_key /etc/ssl/www/privkey.pem;
add_header Strict-Transport-Security "max-age=31536000" always;
```

- `fullchain`: certificate **and** intermediate. The key file: readable only for root.
- **HSTS:** "For one year, come only with https." After the first visit by https, the browser itself turns every `http://` into `https://`, before anything leaves the computer. What is it for? Without it, an attacker in the café catches the first readable `http://` request, before the redirect comes, and keeps the user on http the whole time (**SSL stripping**). Its limits: the **very first** visit is not protected, except if the domain is on the *preload list* that is built into the browsers. And if TLS breaks, the users cannot get around it. With `includeSubDomains`, this also counts for every internal page below, that perhaps has no TLS.
- For the ciphers, use the generator of Mozilla, and do not collect them from old blog posts. Test public pages with SSL Labs.

**The lock is missing although the page has HTTPS: mixed content.** The page itself comes by `https`, but it loads a script or picture by `http://`. Somebody on the way could change the script. So the browser blocks the script, and the page looks broken. Pictures it tries by `https` by itself, and they are missing if that fails. Find these links with the developer tools of the browser (F12, *Console*), change them to `https://`, and serve the files by HTTPS, too.

### How long does it take?

```console
$ curl -s -o /dev/null -w 'tcp %{time_connect} tls %{time_appconnect} first %{time_starttransfer}\n' https://www.shop.example/
tcp 0.039163 tls 0.274926 first 0.298394
```

**`time_appconnect`** is the moment when TLS is ready. tls minus tcp = duration of the handshake: 0.24 s (our lab machine is very slow, normal is one or two round trips). first minus tls = one round trip and the server.

## Worked example

**Problem:** "Since the update of our web server, the payment terminals in the shops do not work. The page works in every browser."

1. The terminals say only "connection error 7". Look at the server: `SSL_do_handshake() failed (SSL: error:0A000102:SSL routines::unsupported protocol) while SSL handshaking, client: 10.1.0.10`.
2. **Unsupported protocol:** the client offers no version that the server has. The update brought a "hardened" configuration with only TLS 1.3.
3. **What do the terminals offer?** A capture, then in Wireshark the field "Supported Versions" of the Client Hello: only TLS 1.2.
4. **Decision:** TLS 1.2 with good ciphers is still secure. Set `ssl_protocols TLSv1.2 TLSv1.3;`.
5. **Test** as such a client: `curl --tls-max 1.2 https://...` works.
6. **Lesson:** before you switch off a version, log for some weeks which versions are used (`$ssl_protocol` in the nginx log).

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

```mermaid
flowchart LR
  client["client<br/>10.1.0.10"] --- r1 --- web["web 10.2.0.80<br/>www.shop.example<br/>blog.shop.example"]
```

The lab makes its own certificate authority. Only the node `client` trusts it.

1. `sudo ./27-tls/setup.sh`
2. `on client curl -v https://www.shop.example/`: find version, cipher, name, dates.
3. **SNI:** `on client openssl s_client -connect www.shop.example:443 -servername blog.shop.example -brief </dev/null`, then with `-noservername` instead of `-servername ...`. (`</dev/null` closes the connection at once.)
4. **What does a listener see?** Second terminal: `on client tcpdump -n -w /tmp/tls.pcap port 443`. Get the blog with curl, stop with Ctrl+C, and open the file with Wireshark or `tshark -n -r - < /tmp/tls.pcap` (with `<`, see the trap in [Wireshark](/networking/07-packet-capture/)). Find the SNI.
5. **TLS 1.2:** the same with `curl --tls-max 1.2`. Which messages are readable now?
6. **Too old:** `on client curl --tls-max 1.1 https://www.shop.example/`.
7. **Not trusted:** `r1` does not trust the CA of the lab, only `client` does: `on r1 curl --resolve www.shop.example:443:10.2.0.80 https://www.shop.example/`.
8. **Hash and signature:** repeat the example from above. You make the keys with:

   ```text
   echo "pay anna 100" > m.txt
   echo "pay anna 900" > m2.txt
   openssl genpkey -algorithm ED25519 -out k.pem
   openssl pkey -in k.pem -pubout -out p.pem
   ```

9. `sudo ./27-tls/teardown.sh`

## Exercises

**Recall**

1. Which key do you use to send a secret to Ben? Which one to sign?
2. What is forward secrecy?
3. What does a listener still see with TLS 1.3?

**Apply**

4. Explain each part of `ECDHE-RSA-AES128-GCM-SHA256`.
5. Which command tests whether 192.0.2.9 has a certificate for `mail.example`?
6. In the lab, let nginx write the TLS version: `log_format tls '$remote_addr $ssl_protocol $ssl_cipher $server_name';` in the http part, and `access_log /run/netlab/access.log tls;`. Then ask with 1.2 and with 1.3.

**Troubleshoot**

7. `curl: (35) ... wrong version number`. What do you check?
8. In the office, all pages show "certificate not trusted", at home everything is fine. The issuer is "Corp Proxy CA". What is happening?
9. A computer rejects all certificates of the world as "not yet valid". What is the reason?

**Design**

10. TLS until the load balancer, or until the server? Name an argument for each.
11. Is 0-RTT a good idea for `POST /transfer`? Why?
12. Your company still has machines with TLS 1.0. How do you protect them without new software?

<details>
<summary>Solutions</summary>

1. His public key. For signing, my private one.
2. Old recordings stay secret, even if the private key of the server is stolen later, because each connection has its own thrown-away secrets.
3. Addresses, ports, amount and time of the data, and the name in the SNI.
4. Key exchange with ephemeral elliptic curves, RSA signature, AES with 128 bits in GCM mode, SHA-256.
5. `openssl s_client -connect 192.0.2.9:443 -servername mail.example -brief </dev/null`.
6. After a `sudo systemctl kill -s HUP netlab-nginx`, the log shows `10.1.0.10 TLSv1.3 TLS_AES_256_GCM_SHA384 www.shop.example`, and with `--tls-max 1.2` the other one.
7. Does the port speak TLS at all? `curl http://HOST:PORT/`. Wrong port, or `listen 443` without `ssl`.
8. TLS inspection by the company proxy. The root certificate of the proxy is missing on this computer.
9. Its clock is in the past (empty battery). Repair the time, use NTP.
10. Load balancer: simple, one place, rules by path. Server: nobody inside can read, required by some rules. Often both: re-encryption.
11. No. The packet can be sent again by an attacker, and the transfer happens twice.
12. An own network segment, and a proxy in front of them that speaks TLS 1.3 to the outside. No way to the internet for them.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./27-tls/break.sh`.

**What the users report:** (1) "https://blog.shop.example/ shows a security warning." (2) "The old cash register cannot connect any more." It can only speak TLS 1.2: `on client curl --tls-max 1.2 https://www.shop.example/`.

<details>
<summary>Solution</summary>

1. `on client curl https://blog.shop.example/`: `no alternative certificate subject name matches target hostname 'blog.shop.example'`. The name is the problem. `on client openssl s_client -connect blog.shop.example:443 -servername blog.shop.example -brief </dev/null` shows `Peer certificate: CN=www.shop.example`. In `/run/netlab/nginx.conf`, the block of the blog has the files `www.chain.pem` and `www.key`. Set them to `blog.chain.pem` and `blog.key`.
2. `curl: (35) ... tlsv1 alert protocol version`. The server has sent an alert: I do not speak this version. `/run/netlab/error.log`: `unsupported protocol`. In the configuration stands `ssl_protocols TLSv1.3;`. Set `TLSv1.2 TLSv1.3`.
3. `sudo systemctl kill -s HUP netlab-nginx`, and test both.

Note: `ssl_protocols` stands in the block of `www`, the default server, but it is valid for all names on this address and port, because the version is negotiated before.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which key does the server use to prove who it is?
- Its public key
+ Its private key
- The key of the client
! It signs the handshake. The public key is in the certificate.

? Why does TLS use symmetric encryption for the data?
+ It is much faster
- It needs no key
- It is older
! The asymmetric part is only for the start.

? What is a hash?
- An encrypted file
+ A fingerprint of fixed length that cannot be turned back
- A password
! One changed character gives a completely different one.

? How many round trips does the TLS 1.3 handshake need (without TCP)?
= 1
! TLS 1.2 needs 2.

? Which extension tells the server the wanted name before the certificate? Type the abbreviation.
~ sni
! Server Name Indication.

? An attacker steals the private key and has old recordings. What protects them?
- SNI
+ Forward secrecy
- A longer password
! Ephemeral key exchange (ECDHE).

? `certificate has expired`, but the certificate is new. What do you check?
- The cable
+ The clock of the client
- The cipher
! Time is checked on the client.

? What does ALPN choose?
- The certificate
+ The protocol inside, for example HTTP/2
- The IP address
! h2 or http/1.1.

? Which hash methods are broken and should not be used?
- SHA-256 and SHA-384
+ MD5 and SHA-1
- SHA-3
! Different files with the same hash can be made.

? What is wrong with `curl -k` in a script?
+ It does not check with whom it is talking
- It does not encrypt
- It is slower
! An attacker in the middle can read everything.
```

## Common mistakes

- **Switching the check off.**
- **Only the certificate without the chain.** (Next page.)
- **Testing by address:** `https://10.2.0.80/` does not fit a certificate that contains only names. (An address works only if it stands in the SAN itself, as `IP:10.2.0.80`.)
- **Private keys in Git, in mails, in container images.**
- **HSTS for a year on the first day.** Start with 5 minutes.
- **"Encrypted, so it is trustworthy."** Phishing pages have valid certificates too. The lock says only: you are really talking to this name.

## In production

- **Kubernetes:** the Ingress ends TLS, the certificate is in a Secret. Service meshes (Istio, Linkerd) make TLS between all Pods automatically, on both sides.
- **Clouds:** AWS ACM gives certificates for load balancers for free and renews them. With "security policies", you choose versions and ciphers.
- **Database connections** often accept "TLS without a check" by default. `sslmode=require` in PostgreSQL encrypts, but only `verify-full` also checks the name.
- **Compliance:** PCI DSS demands TLS 1.2 or higher.

## Oral questions

1. *Explain HTTPS to your grandmother.* Strong answer: locked box, seal, identity card, colours. ([Mental model](#mental-model))
2. *Go through the TLS 1.3 handshake.* Strong answer: both hellos with key shares, certificate, proof with signature, finished; one round trip. ([The handshake](#the-handshake-of-tls-13))
3. *Why two kinds of encryption?* Strong answer: speed and key distribution, hybrid. ([The four tools](#the-four-tools))
4. *Which TLS faults do you know, and how do you tell them apart?* Strong answer: name, trust, time, version, wrong port, with messages. ([Errors](#errors-and-what-they-mean))
5. *What can the owner of the Wi-Fi still see?* Strong answer: addresses, SNI, amounts, DNS if not encrypted. ([SNI](#sni-many-names-on-one-address))

## Cheat sheet

| Task | Command |
| --- | --- |
| Short check | `openssl s_client -connect HOST:443 -servername NAME -brief </dev/null` |
| Show the chain | `openssl s_client -connect HOST:443 -servername NAME -showcerts </dev/null` |
| One version | `openssl s_client ... -tls1_2`, `curl --tls-max 1.2` |
| Mail with STARTTLS | `openssl s_client -starttls smtp -connect HOST:587` |
| Duration | `curl -w '%{time_connect} %{time_appconnect}\n' -o /dev/null -s URL` |
| Fingerprint of a file | `sha256sum FILE` |

Good: TLS 1.3 and 1.2, ECDHE, AES-GCM, ChaCha20-Poly1305, SHA-256. Bad: SSL, TLS 1.0 and 1.1, RC4, 3DES, MD5, SHA-1.

## Primary sources

- [RFC 8446: TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446), [RFC 5246: TLS 1.2](https://www.rfc-editor.org/rfc/rfc5246), [RFC 6066: SNI](https://www.rfc-editor.org/rfc/rfc6066), [RFC 7301: ALPN](https://www.rfc-editor.org/rfc/rfc7301)
- [The illustrated TLS 1.3 connection](https://tls13.xargs.org/): every byte explained
- [Mozilla: server configuration](https://wiki.mozilla.org/Security/Server_Side_TLS), [openssl-s_client(1)](https://docs.openssl.org/3.5/man1/openssl-s_client/)

```next
You can explain to anybody how strangers get a common secret in public.
But the whole thing stands on one leg: the passport. If I can make a false passport, the best encryption is useless. Who gives out these passports, and why does your browser believe a company that you have never heard of?
/networking/28-certificates/ | Certificates
```
