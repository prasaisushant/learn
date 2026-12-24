// The order and the names of the Bash pages in the menu. A new page must be added here.
export const bashGroups = [
  {
    label: 'First scripts',
    pages: [
      '01-first-script',
      '02-variables',
      '03-quoting',
      '04-input-and-arguments',
      '05-decisions',
      '06-numbers',
      '07-loops',
      '08-streams',
      '09-functions',
    ],
  },
  {
    label: 'Text, files and data',
    pages: [
      '10-text',
      '11-files-and-wildcards',
      '12-patterns',
      '13-arrays',
      '14-reading-data',
      '15-text-tools',
      '16-json-and-apis',
      '16b-more-json',
      '17-project-sales-report',
    ],
  },
  {
    label: 'Scripts that others can trust',
    pages: [
      '18-errors',
      '19-clean-up-and-signals',
      '20-options',
      '21-safe-changes',
      '22-debugging',
      '23-testing',
      '24-structure-and-style',
      '25-unattended',
      '26-project-backup',
    ],
  },
  {
    label: 'How Bash works inside',
    pages: [
      '27-expansion',
      '28-processes',
      '29-file-descriptors',
      '30-parallel',
      '31-performance',
      '32-security',
      '33-portability',
    ],
  },
  {
    label: 'Bash in infrastructure',
    pages: [
      '34-own-commands',
      '35-many-servers',
      '36-containers-and-pipelines',
      '37-releases',
      '38-project-job-queue',
      '39-project-friday',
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
