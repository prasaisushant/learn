// The order and the names of the pages in programming/go in the menu. A new page must be added here.
// An entry is the name of the page file, or { page, label } for another name in the menu.
export const goGroups = [
  {
    label: 'First programs',
    pages: [
      { page: '01-first-program', label: 'First program' },
      { page: '02-values-and-types', label: 'Values and types' },
      { page: '03-decisions-and-loops', label: 'Decisions and loops' },
      { page: '04-functions', label: 'Functions' },
      { page: '05-slices', label: 'Slices' },
      { page: '06-maps', label: 'Maps' },
      { page: '07-strings', label: 'Strings, bytes and runes' },
    ],
  },
  {
    label: 'The language in depth',
    pages: [
      { page: '08-pointers', label: 'Pointers' },
      { page: '09-structs-and-methods', label: 'Structs and methods' },
      { page: '10-interfaces', label: 'Interfaces' },
      { page: '11-errors', label: 'Errors' },
      { page: '12-generics', label: 'Generics' },
      { page: '13-packages-and-modules', label: 'Packages and modules' },
      { page: '14-iterators', label: 'Iterators' },
      { page: '15-project-disk-report', label: 'Project: disk report' },
    ],
  },
  {
    label: 'Code that others can trust',
    pages: [
      { page: '16-testing', label: 'Testing' },
      { page: '17-benchmarks-and-fuzzing', label: 'Benchmarks and fuzzing' },
      { page: '18-code-tools', label: 'Tools for your code' },
      { page: '19-debugging', label: 'Debugging and logs' },
    ],
  },
  {
    label: 'Doing many things at once',
    pages: [
      { page: '20-goroutines', label: 'Goroutines' },
      { page: '21-channels', label: 'Channels' },
      { page: '22-shared-memory', label: 'Shared memory' },
      { page: '23-context', label: 'Context' },
      { page: '24-patterns', label: 'Patterns' },
      { page: '25-concurrency-faults', label: 'Typical faults' },
      { page: '26-project-port-checker', label: 'Project: port checker' },
    ],
  },
  {
    label: 'Tools and services',
    pages: [
      { page: '27-command-line-tools', label: 'Command-line tools' },
      { page: '28-files-and-json', label: 'Files, JSON and YAML' },
      { page: '29-http-clients', label: 'HTTP clients' },
      { page: '30-http-servers', label: 'HTTP servers' },
      { page: '31-grpc', label: 'gRPC' },
      { page: '32-databases', label: 'Databases' },
      { page: '33-metrics-and-traces', label: 'Metrics and traces' },
      { page: '34-project-exporter', label: 'Project: metrics exporter' },
    ],
  },
  {
    label: 'How Go works inside',
    pages: [
      { page: '35-scheduler', label: 'The scheduler' },
      { page: '36-memory', label: 'Memory' },
      { page: '37-garbage-collector', label: 'The garbage collector' },
      { page: '38-profiling', label: 'Profiling' },
      { page: '39-cgo-and-unsafe', label: 'cgo and unsafe' },
    ],
  },
  {
    label: 'Complex systems',
    pages: [
      { page: '40-network-protocols', label: 'Network protocols' },
      { page: '41-storage-engine', label: 'A storage engine' },
      { page: '42-message-queue', label: 'A message queue' },
      { page: '43-load-balancer', label: 'A load balancer' },
      { page: '44-consensus', label: 'Consensus' },
      { page: '45-job-scheduler', label: 'A distributed scheduler' },
    ],
  },
  {
    label: 'Cloud native Go',
    pages: [
      { page: '46-releasing', label: 'Building and releasing' },
      { page: '47-kubernetes-client', label: 'The Kubernetes client' },
      { page: '48-controllers', label: 'Controllers' },
      { page: '49-terraform-providers', label: 'Terraform providers' },
      { page: '50-reading-large-projects', label: 'Reading large projects' },
    ],
  },
  {
    label: 'Interview preparation',
    pages: [
      { page: '95-interview-questions', label: 'Interview questions' },
      { page: '96-interview-tasks', label: 'Interview tasks' },
    ],
  },
  {
    label: 'To look things up',
    pages: [
      { page: '99-cheat-sheet', label: 'Go cheat sheet' },
    ],
  },
];
