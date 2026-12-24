// The order and the names of the pages in programming/rust in the menu. A new page must be added here.
// An entry is the name of the page file, or { page, label } for another name in the menu.
export const rustGroups = [
  {
    label: 'First programs',
    pages: [
      '01-first-program',
      '02-values-and-types',
      '03-variables',
      '04-functions',
      '05-decisions-and-loops',
      '06-input-and-programs',
    ],
  },
  {
    label: 'Ownership',
    pages: [
      '07-stack-and-heap',
      '08-ownership',
      '09-borrowing',
      '10-strings-and-slices',
      '11-structs',
      '12-lifetimes',
      '13-borrow-checker',
    ],
  },
  {
    label: 'Types and traits',
    pages: [
      '14-enums',
      '15-errors',
      '16-collections',
      '17-traits',
      '18-trait-objects',
      '19-closures',
      '20-iterators',
      '21-smart-pointers',
      '22-project-grep',
    ],
  },
  {
    label: 'Code that others can trust',
    pages: [
      '23-modules',
      '24-testing',
      '25-tools',
      '26-interface-design',
      '27-project-log-analyser',
    ],
  },
  {
    label: 'Concurrency and async',
    pages: [
      '28-threads-and-channels',
      '29-shared-state',
      '30-atomics',
      '31-how-async-works',
      '32-tokio',
      '33-async-in-depth',
      '34-project-health-checker',
    ],
  },
  {
    label: 'Tools and services',
    pages: [
      '35-command-line-tools',
      '36-data-formats',
      '37-http-clients',
      '38-web-services',
      '39-databases',
      '40-observability',
      '41-grpc-and-queues',
      '42-building-and-releasing',
    ],
  },
  {
    label: 'Systems programming',
    pages: [
      '43-performance',
      '44-unsafe-rust',
      '45-working-with-c',
      '46-macros',
      '47-linux',
      '48-ebpf',
      '49-embedded',
      '50-webassembly',
      '51-project-container-starter',
    ],
  },
  {
    label: 'Complex systems',
    pages: [
      '52-load-balancer',
      '53-storage-engine',
      '54-database-server',
      '55-replicated-store',
      '56-job-system',
      '57-kubernetes-operator',
      '58-large-systems',
    ],
  },
  {
    label: 'Interview preparation',
    pages: [
      '95-interview-questions',
      '96-interview-tasks',
      '99-cheat-sheet',
    ],
  },
];
