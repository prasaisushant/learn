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
];
