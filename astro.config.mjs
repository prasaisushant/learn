// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import mermaid from 'astro-mermaid';
import quiz from './src/quiz/integration.mjs';
import visuals from './src/visuals/integration.mjs';
import { networkingGroups } from './src/networking-menu.mjs';

// Each directory under src/content/docs/ becomes a sidebar group. New pages in
// it are added automatically, sorted by their `sidebar.order` frontmatter.
const section = (label, directory) => ({
  label,
  collapsed: true,
  items: [{ autogenerate: { directory } }],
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
        section('Linux', 'linux'),
        {
          label: 'Networking',
          collapsed: true,
          items: [
            'networking',
            ...networkingGroups.map(({ label, pages }) => ({
              label,
              collapsed: true,
              items: pages.map((entry) =>
                typeof entry === 'string'
                  ? `networking/${entry}`
                  : { slug: `networking/${entry.page}`, label: entry.label },
              ),
            })),
          ],
        },
        section('Security', 'security'),
        section('Containers and Kubernetes', 'kubernetes'),
        section('DevOps', 'devops'),
        section('Cloud', 'cloud'),
        section('Observability', 'observability'),
        section('System design', 'system-design'),
      ],
    }),
  ],
});
