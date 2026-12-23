// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import mermaid from 'astro-mermaid';
import quiz from './src/quiz/integration.mjs';
import visuals from './src/visuals/integration.mjs';
import { linuxGroups } from './src/linux-menu.mjs';
import { networkingGroups } from './src/networking-menu.mjs';

// Each directory under src/content/docs/ becomes a sidebar group. New pages in
// it are added automatically, sorted by their `sidebar.order` frontmatter.
const section = (label, directory) => ({
  label,
  collapsed: true,
  items: [{ autogenerate: { directory } }],
});

// A subject with many pages: its overview, then topic groups from a menu file,
// then single pages that belong to no group.
const groupedSection = (label, directory, groups, last = []) => ({
  label,
  collapsed: true,
  items: [
    directory,
    ...groups.map((group) => ({
      label: group.label,
      collapsed: true,
      items: group.pages.map((entry) =>
        typeof entry === 'string'
          ? `${directory}/${entry}`
          : { slug: `${directory}/${entry.page}`, label: entry.label },
      ),
    })),
    ...last.map((page) => `${directory}/${page}`),
  ],
});

export default defineConfig({
  site: 'https://learn.sushantprasai.com.np',
  integrations: [
    // Must come before Starlight so it sees the mermaid code blocks first.
    mermaid({ autoTheme: true }),
    quiz(),
    visuals(),
    starlight({
      title: 'Infrastructure Notes',
      description:
        'Practical notes on Linux, networking, security, Kubernetes, DevOps and cloud.',
      customCss: ['./src/quiz/quiz.css', './src/visuals/visuals.css', './src/menu.css'],
      social: [
        { icon: 'github', label: 'GitHub', href: 'https://github.com/prasaisushant/learn' },
      ],
      sidebar: [
        groupedSection('Linux', 'linux', linuxGroups, ['99-cheat-sheet']),
        groupedSection('Networking', 'networking', networkingGroups),
        {
          label: 'Programming and Git',
          collapsed: true,
          items: [
            'programming',
            'programming/01-languages',
            section('Python', 'programming/python'),
            section('Go', 'programming/go'),
            section('Rust', 'programming/rust'),
          ],
        },
        section('Security', 'security'),
        section('Containers and Kubernetes', 'kubernetes'),
        section('DevOps', 'devops'),
        section('Cloud', 'cloud'),
        section('Databases and messaging', 'databases'),
        section('Virtualization and storage', 'virtualization'),
        section('Observability', 'observability'),
        section('SRE and reliability', 'sre'),
        section('System design', 'system-design'),
      ],
    }),
  ],
});
