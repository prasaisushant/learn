// The order and the names of the networking pages in the menu. A new page must be added here.
// An entry is the name of the page file, or { page, label } for another name in the menu.
export const networkingGroups = [
  {
    label: 'Basics for beginners',
    pages: [
      { page: '00-1-first-look', label: 'How the internet works' },
      { page: '00-2-bits-and-numbers', label: 'Bits, bytes and number systems' },
      { page: '00-3-addresses', label: 'MAC and IP addresses' },
      { page: '00-4-how-a-message-travels', label: 'Packets, ports and DNS' },
      { page: '00-5-first-commands', label: 'First network commands' },
      { page: '00-6-words', label: 'Glossary' },
    ],
  },
  {
    label: 'Network fundamentals',
    pages: [
      '01-what-is-a-network',
      '02-layers',
      '05-cables-and-ports',
      '03-ipv4-addresses',
      '06-ethernet-and-arp',
      '07-packet-capture',
      '08-wifi',
      '09-home-and-office',
    ],
  },
  {
    label: 'Subnetting, switching and IPv6',
    pages: [
      '04-subnetting',
      '10-network-devices',
      '11-vlans',
      '12-loops-and-bundles',
      '13-ipv6',
    ],
  },
  {
    label: 'Routing',
    pages: [
      '14-routing',
      '15-ospf',
      '16-gateway-redundancy',
      '17-bgp',
    ],
  },
  {
    label: 'Transport and network services',
    pages: [
      '18-tcp-and-udp',
      '20-dhcp',
      '21-dns',
      '23-nat',
      { page: '19-tcp-performance', label: 'TCP performance' },
      '22-dns-advanced',
      '24-monitoring',
      '25-mail-and-files',
    ],
  },
  {
    label: 'Web, TLS and load balancing',
    pages: [
      '26-http',
      '27-tls',
      '28-certificates',
      '29-load-balancing',
    ],
  },
  {
    label: 'Network security and VPN',
    pages: [
      '30-firewalls-and-acls',
      '31-local-attacks',
      '32-network-defence',
      '33-wireguard',
      '34-ipsec-and-openvpn',
    ],
  },
  {
    label: 'Virtual and cloud networks',
    pages: [
      '35-tunnels-and-overlays',
      '36-container-networking',
      '37-kubernetes-networking',
      '38-cloud-networking',
    ],
  },
  {
    label: 'Design, operations and troubleshooting',
    pages: [
      '39-qos-and-multicast',
      '41-network-design',
      '42-network-operations',
      '40-automation',
      '43-troubleshooting',
      '44-one-request',
    ],
  },
  {
    label: 'Exams and reference',
    pages: [
      '90-practice-ccna',
      '91-practice-network-plus',
      '92-practice-a-plus',
      '93-practice-subnetting',
      '98-exam-map',
      '99-cheat-sheet',
    ],
  },
  {
    label: 'Interview preparation',
    pages: ['95-interview-questions', '96-interview-tasks'],
  },
];
