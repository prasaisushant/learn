// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import mermaid from 'astro-mermaid';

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
    starlight({
      title: 'Infrastructure Notes',
      description:
        'Practical notes on Linux, networking, security, Kubernetes, DevOps and cloud.',
      social: [
        { icon: 'github', label: 'GitHub', href: 'https://github.com/prasaisushant/learn' },
      ],
      sidebar: [
        section('Linux', 'linux'),
        section('Networking', 'networking'),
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
