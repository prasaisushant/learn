// The order and the names of the pages in programming/deploying in the menu. A new page must be added here.
// An entry is the name of the page file, or { page, label } for another name in the menu.
export const deployingGroups = [
  {
    label: 'What every service needs',
    pages: [
      '01-from-code-to-service',
      { page: '02-container-images', label: 'Container images' },
      '03-running-well',
    ],
  },
  {
    label: 'Java',
    pages: ['04-java-basics', '05-java-applications', '06-java-troubleshooting'],
  },
  {
    label: '.NET',
    pages: ['07-dotnet-basics', '08-dotnet-production'],
  },
  {
    label: 'JavaScript and the web',
    pages: ['09-nodejs-basics', '10-nodejs-production', '11-react', '12-nextjs'],
  },
  {
    label: 'More languages',
    pages: ['13-php', '14-ruby', '15-c-and-cpp', { page: '16-more-languages', label: 'Field guide to other languages' }],
  },
  {
    label: 'Delivery and repair',
    pages: ['17-pipelines', { page: '18-kubernetes', label: 'Kubernetes for applications' }, { page: '19-unknown-service', label: 'Repair an unknown service' }],
  },
  {
    label: 'Reference',
    pages: [{ page: '99-cheat-sheet', label: 'Cheat sheet' }],
  },
  {
    label: 'Interview preparation',
    pages: ['95-interview-questions', '96-interview-tasks'],
  },
];
