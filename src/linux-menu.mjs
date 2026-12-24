// The order and the names of the Linux pages in the menu. A new page must be added here.
// An entry is the name of the page file, or { page, label } for another name in the menu.
export const linuxGroups = [
  {
    label: 'Command line basics',
    pages: ['28-what-is-linux', '01-shell', '22-terminal', '19-text-tools'],
  },
  {
    label: 'Files, users and packages',
    pages: [
      '02-files',
      '03-permissions',
      { page: '04-packages', label: 'Packages on Ubuntu' },
      { page: '27-packages-redhat', label: 'Packages on Red Hat' },
    ],
  },
  {
    label: 'Processes, services and logs',
    pages: ['05-processes', '06-signals', '07-systemd', '08-logs'],
  },
  {
    label: 'Storage and boot',
    pages: ['09-storage', '25-storage-advanced', '10-boot'],
  },
  {
    label: 'Networking and remote access',
    pages: ['11-networking', '12-ssh'],
  },
  {
    label: 'Security and hardening',
    pages: ['13-firewalls', '14-mandatory-access', '26-hardening'],
  },
  {
    label: 'Internals, memory and containers',
    pages: ['21-how-linux-works', '23-memory', '15-cgroups', '24-containers'],
  },
  {
    label: 'Performance and troubleshooting',
    pages: ['16-performance', '17-tracing', '18-troubleshooting'],
  },
  {
    label: 'To look things up',
    pages: ['99-cheat-sheet'],
  },
  {
    label: 'Interview preparation',
    pages: ['95-interview-questions', '96-interview-tasks'],
  },
];
