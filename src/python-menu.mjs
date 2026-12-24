// The order and the names of the Python pages in the menu. A new page must be added here.
// An entry is the name of the page file, or { page, label } for another name in the menu.
export const pythonGroups = [
  {
    label: 'First programs',
    pages: [
      '01-what-is-programming',
      '02-running-python',
      '03-values-and-variables',
      '04-text',
      '05-decisions-and-loops',
      '06-lists-and-tuples',
      '07-dictionaries-and-sets',
      '08-functions',
    ],
  },
  {
    label: 'The language in depth',
    pages: [
      '09-files-and-paths',
      '10-errors',
      '11-modules-and-packages',
      '12-generators',
      '13-classes',
      '14-data-model',
      '15-decorators',
      '16-type-hints',
      '56-regular-expressions',
    ],
  },
  {
    label: 'Code that others can trust',
    pages: [
      '17-environments',
      '18-testing',
      '19-debugging',
      '20-style-and-checks',
      '21-logging',
    ],
  },
  {
    label: 'Automation for infrastructure',
    pages: [
      '22-command-line-tools',
      '23-other-programs',
      '24-data-formats',
      '25-http-and-apis',
      '26-servers-and-cloud',
      '27-databases',
    ],
  },
  {
    label: 'Doing many things at once',
    pages: [
      '28-threads',
      '29-processes',
      '30-asyncio',
      '31-choosing',
    ],
  },
  {
    label: 'How Python works inside',
    pages: [
      '32-memory',
      '33-bytecode',
      '34-performance',
      '35-extensions',
    ],
  },
  {
    label: 'Production',
    pages: [
      '36-web-services',
      '37-packaging',
      '38-containers',
      '39-security',
    ],
  },
  {
    label: 'Complex systems',
    pages: [
      '40-larger-programs',
      '41-failure',
      '42-job-queue',
      '43-streams',
      '44-several-machines',
      '45-changes',
      '46-plugins',
      '47-observing',
      '48-load',
    ],
  },
  {
    label: 'Projects',
    pages: [
      '49-project-log-report',
      '50-project-backup-checker',
      '51-project-cloud-inventory',
      '52-project-small-service',
      '53-project-job-system',
      '54-project-configuration-tool',
      '55-project-monitoring-system',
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
    pages: [{ page: '99-cheat-sheet', label: 'Python cheat sheet' }],
  },
];
