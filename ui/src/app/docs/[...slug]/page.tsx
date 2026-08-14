"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

interface DocEntry {
  path: string;
  title: string;
}

const DOC_SECTIONS = [
  {
    group: "Getting Started",
    pages: [
      "getting-started/index",
      "getting-started/prerequisites",
      "getting-started/first-agent",
      "getting-started/connect-telephony",
      "getting-started/add-tools-and-knowledge-base",
      "getting-started/send-call-data-with-webhooks",
      "getting-started/trigger-calls-from-your-backend",
      "getting-started/troubleshooting",
    ],
  },
  {
    group: "Core Concepts",
    pages: [
      "core-concepts/workflows-and-agents",
      "core-concepts/calls-and-runs",
      "core-concepts/campaigns",
      "core-concepts/context-and-variables",
      "core-concepts/how-converso-works",
    ],
  },
  {
    group: "Voice Agent",
    pages: [
      "voice-agent/introduction",
      "voice-agent/agent",
      "voice-agent/start-call",
      "voice-agent/end-call",
      "voice-agent/api-trigger",
      "voice-agent/global",
      "voice-agent/webhook",
      "voice-agent/editing-a-workflow",
      "voice-agent/template-variables",
      "voice-agent/knowledge-base",
      "voice-agent/pre-call-data-fetch",
      "voice-agent/pre-recorded-audio",
      "voice-agent/qa",
      "voice-agent/add-to-website",
      "voice-agent/tools/introduction",
      "voice-agent/tools/end-call",
      "voice-agent/tools/call-transfer",
      "voice-agent/tools/http-api",
      "voice-agent/tools/mcp-tool",
    ],
  },
  {
    group: "Configurations",
    pages: [
      "configurations/agent-uuid",
      "configurations/api-keys",
      "configurations/inference-providers",
      "configurations/interruption",
      "configurations/llm",
      "configurations/tracing",
      "configurations/transcriber",
      "configurations/voice",
    ],
  },
  {
    group: "Integrations",
    pages: [
      "integrations/overview",
      "integrations/mcp",
      "integrations/paygent",
      "integrations/tuner",
      "integrations/telephony/overview",
      "integrations/telephony/inbound",
      "integrations/telephony/twilio",
      "integrations/telephony/vonage",
      "integrations/telephony/telnyx",
      "integrations/telephony/plivo",
      "integrations/telephony/vicidial",
      "integrations/telephony/vobiz",
      "integrations/telephony/cloudonix",
      "integrations/telephony/agent-stream",
      "integrations/telephony/asterisk-ari",
      "integrations/telephony/custom",
      "integrations/telephony/webhooks",
    ],
  },
  {
    group: "Deployment",
    pages: [
      "deployment/introduction",
      "deployment/docker",
      "deployment/authentication",
      "deployment/custom-domain",
      "deployment/heroku",
      "deployment/scaling",
      "deployment/update",
    ],
  },
  {
    group: "API Reference",
    pages: [
      "api-reference/overview",
      "api-reference/authentication",
      "api-reference/errors",
      "api-reference/agents",
      "api-reference/agents/create-from-template",
      "api-reference/agents/create-from-definition",
      "api-reference/agents/get",
      "api-reference/agents/list",
      "api-reference/agents/update",
      "api-reference/agents/archive",
      "api-reference/agents/validate",
      "api-reference/agents/count",
      "api-reference/agents/runs/list",
      "api-reference/agents/runs/get",
      "api-reference/agents/runs/create",
      "api-reference/api-keys/create",
      "api-reference/api-keys/list",
      "api-reference/api-keys/archive",
      "api-reference/api-keys/reactivate",
      "api-reference/campaigns",
      "api-reference/campaigns/create",
      "api-reference/campaigns/get",
      "api-reference/campaigns/list",
      "api-reference/campaigns/start",
      "api-reference/campaigns/pause",
      "api-reference/campaigns/resume",
      "api-reference/campaigns/update",
      "api-reference/campaigns/upload-contacts",
      "api-reference/campaigns/runs",
      "api-reference/campaigns/progress",
      "api-reference/runs",
      "api-reference/runs/list-runs",
      "api-reference/runs/get-run",
      "api-reference/runs/trigger",
      "api-reference/runs/trigger-workflow",
      "api-reference/runs/download",
      "api-reference/runs/inbound",
      "api-reference/telephony-configs",
      "api-reference/telephony-configs/create",
      "api-reference/telephony-configs/get",
      "api-reference/telephony-configs/list",
      "api-reference/telephony-configs/update",
      "api-reference/telephony-configs/delete",
      "api-reference/telephony-configs/providers",
      "api-reference/telephony-configs/set-default-outbound",
      "api-reference/telephony-configs/phone-numbers/create",
      "api-reference/telephony-configs/phone-numbers/get",
      "api-reference/telephony-configs/phone-numbers/list",
      "api-reference/telephony-configs/phone-numbers/update",
      "api-reference/telephony-configs/phone-numbers/delete",
      "api-reference/telephony-configs/phone-numbers/set-default-caller",
    ],
  },
  {
    group: "Developer",
    pages: [
      "developer/environment-variables",
      "developer/webhooks",
      "developer/workflow-schema",
    ],
  },
  {
    group: "SDKs",
    pages: [
      "sdks/introduction",
      "sdks/build-an-agent",
      "sdks/outbound-calls",
    ],
  },
  {
    group: "Contribution",
    pages: [
      "contribution/setup",
      "contribution/reference",
    ],
  },
];

// Simple markdown to HTML converter (handles headings, bold, italic, code, links, lists, etc.)
function mdxToHtml(md: string): string {
  let html = md;

  // Remove YAML frontmatter
  html = html.replace(/^---[\s\S]*?---\n*/, "");

  // Remove Mintlify components but keep their content
  html = html.replace(/<(Note|Warning|Info|Tip|Accordion|AccordionGroup|Expandable|Card|CardGroup|Steps|Step|Tabs|Tab|Frame|Columns|Column)[^>]*>/g, '<div class="docs-component">');
  html = html.replace(/<\/(Note|Warning|Info|Tip|Accordion|AccordionGroup|Expandable|Card|CardGroup|Steps|Step|Tabs|Tab|Frame|Columns|Column)>/g, '</div>');
  
  // Remove iframe, img, and other JSX self-closing tags (replace with placeholder)
  html = html.replace(/<iframe[^>]*>/g, '<div class="docs-placeholder">[Embedded content]</div>');
  html = html.replace(/<\/iframe>/g, '');
  html = html.replace(/<img[^>]*\/?>/g, (match) => {
    const srcMatch = match.match(/src="([^"]*)"/);
    const altMatch = match.match(/alt="([^"]*)"/);
    return srcMatch ? `<img src="${srcMatch[1]}" alt="${altMatch?.[1] || ''}" style="max-width:100%;border-radius:8px;margin:12px 0" />` : '';
  });
  html = html.replace(/<CodeGroup[^>]*>/g, '<div>');
  html = html.replace(/<\/CodeGroup>/g, '</div>');
  html = html.replace(/<Params[^>]*>/g, '<div>');
  html = html.replace(/<\/Params>/g, '</div>');
  html = html.replace(/<Param[^>]*>/g, '<div class="param">');
  html = html.replace(/<\/Param>/g, '</div>');
  html = html.replace(/<ResponseField[^>]*>/g, '<div class="param">');
  html = html.replace(/<\/ResponseField>/g, '</div>');
  html = html.replace(/<Icon[^>]*>/g, '');
  html = html.replace(/<\/Icon>/g, '');

  // Headings
  html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>');
  html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>');
  html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>');

  // Bold and italic
  html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');

  // Inline code
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

  // Code blocks
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code class="language-$1">$2</code></pre>');

  // Links — [text](url)
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (match, text, url) => {
    // Convert relative doc links to /docs/ paths
    if (!url.startsWith('http') && !url.startsWith('#')) {
      const cleanUrl = url.replace(/\.mdx?$/, '');
      return `<a href="/docs/${cleanUrl}">${text}</a>`;
    }
    return `<a href="${url}" target="_blank" rel="noopener">${text}</a>`;
  });

  // Unordered lists
  html = html.replace(/^- (.+)$/gm, '<li>$1</li>');
  html = html.replace(/(<li>.*<\/li>\n?)+/g, (match) => `<ul>${match}</ul>`);

  // Ordered lists
  html = html.replace(/^\d+\. (.+)$/gm, '<li class="ordered">$1</li>');
  
  // Blockquotes
  html = html.replace(/^> (.+)$/gm, '<blockquote>$1</blockquote>');

  // Horizontal rules
  html = html.replace(/^---$/gm, '<hr/>');

  // Tables (basic)
  html = html.replace(/^\|(.+)\|$/gm, (match) => {
    const cells = match.split('|').filter(c => c.trim() && c.trim() !== '---');
    if (cells.length === 0) return '';
    return `<tr>${cells.map(c => `<td>${c.trim()}</td>`).join('')}</tr>`;
  });

  // Paragraphs — wrap loose text lines
  html = html.replace(/^(.+)$/gm, (match) => {
    if (match.startsWith('<')) return match;
    if (match.trim() === '') return '';
    return `<p>${match}</p>`;
  });

  return html;
}

function getTitleFromFrontmatter(md: string): string {
  const match = md.match(/^---[\s\S]*?title:\s*"([^"]+)"/);
  return match ? match[1] : "";
}

function prettifyPath(path: string): string {
  const parts = path.split('/');
  const last = parts[parts.length - 1];
  return last.split('-').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

export default function DocsPage() {
  const pathname = usePathname();
  const [content, setContent] = useState<string>("");
  const [title, setTitle] = useState<string>("Documentation");
  const [loading, setLoading] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Extract the doc path from the URL: /docs/getting-started/index -> getting-started/index
  const docPath = pathname?.replace(/^\/docs\/?/, "") || "";

  useEffect(() => {
    async function loadDoc() {
      setLoading(true);
      let path = docPath || "getting-started/index";
      // Try .mdx first
      try {
        const res = await fetch(`/docs-static/${path}.mdx`);
        if (res.ok) {
          const text = await res.text();
          setTitle(getTitleFromFrontmatter(text) || prettifyPath(path));
          setContent(mdxToHtml(text));
          setLoading(false);
          return;
        }
      } catch {}
      // Try as-is
      try {
        const res = await fetch(`/docs-static/${path}`);
        if (res.ok) {
          const text = await res.text();
          setTitle(getTitleFromFrontmatter(text) || prettifyPath(path));
          setContent(mdxToHtml(text));
        }
      } catch {}
      setLoading(false);
    }
    loadDoc();
  }, [docPath]);

  return (
    <div style={{ display: "flex", minHeight: "100vh", background: "#f0f2f5" }}>
      {/* Sidebar */}
      <div
        style={{
          width: sidebarOpen ? "280px" : "0px",
          minWidth: sidebarOpen ? "280px" : "0px",
          background: "#0d2745",
          color: "#f0f2f5",
          overflowY: "auto",
          transition: "width 0.2s, min-width 0.2s",
          position: "sticky",
          top: 0,
          height: "100vh",
          flexShrink: 0,
        }}
      >
        {sidebarOpen && (
          <div style={{ padding: "20px 16px" }}>
            <Link
              href="/overview"
              style={{
                color: "#3498db",
                fontSize: "13px",
                marginBottom: "16px",
                display: "inline-block",
                textDecoration: "none",
              }}
            >
              ← Back to Converso
            </Link>
            <h2
              style={{
                fontSize: "18px",
                fontWeight: 700,
                margin: "0 0 20px 0",
                color: "#f0f2f5",
              }}
            >
              Converso Docs
            </h2>
            {DOC_SECTIONS.map((section) => (
              <div key={section.group} style={{ marginBottom: "20px" }}>
                <h3
                  style={{
                    fontSize: "11px",
                    fontWeight: 600,
                    textTransform: "uppercase",
                    letterSpacing: "0.5px",
                    color: "#3498db",
                    margin: "0 0 8px 0",
                  }}
                >
                  {section.group}
                </h3>
                {section.pages.map((page) => {
                  const isActive = docPath === page;
                  return (
                    <Link
                      key={page}
                      href={`/docs/${page}`}
                      style={{
                        display: "block",
                        padding: "5px 12px",
                        fontSize: "13px",
                        color: isActive ? "#fff" : "#a0b4c8",
                        background: isActive ? "#1a5276" : "transparent",
                        borderRadius: "6px",
                        textDecoration: "none",
                        marginBottom: "2px",
                        transition: "all 0.15s",
                      }}
                    >
                      {prettifyPath(page)}
                    </Link>
                  );
                })}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Toggle button */}
      <button
        onClick={() => setSidebarOpen(!sidebarOpen)}
        style={{
          position: "fixed",
          left: sidebarOpen ? "280px" : "0px",
          top: "50%",
          transform: "translateY(-50%)",
          background: "#0d2745",
          color: "#3498db",
          border: "none",
          borderRadius: "0 8px 8px 0",
          padding: "12px 6px",
          cursor: "pointer",
          zIndex: 100,
          transition: "left 0.2s",
          fontSize: "14px",
        }}
      >
        {sidebarOpen ? "◀" : "▶"}
      </button>

      {/* Main content */}
      <div
        style={{
          flex: 1,
          padding: "40px 60px",
          maxWidth: "900px",
          margin: "0 auto",
        }}
      >
        {loading ? (
          <div style={{ textAlign: "center", paddingTop: "100px", color: "#0d2745" }}>
            Loading documentation...
          </div>
        ) : (
          <>
            <div
              style={{
                marginBottom: "20px",
                fontSize: "13px",
                color: "#999",
              }}
            >
              <Link href="/docs/getting-started/index" style={{ color: "#3498db", textDecoration: "none" }}>
                Docs
              </Link>
              {" / "}
              {title}
            </div>
            <h1
              style={{
                fontSize: "32px",
                fontWeight: 700,
                color: "#0d2745",
                marginBottom: "24px",
                borderBottom: "2px solid #e0e0e0",
                paddingBottom: "12px",
              }}
            >
              {title}
            </h1>
            <div
              className="docs-content"
              dangerouslySetInnerHTML={{ __html: content }}
              style={{
                color: "#333",
                fontSize: "15px",
                lineHeight: "1.7",
              }}
            />
          </>
        )}
      </div>

      <style>{`
        .docs-content h1 { font-size: 26px; font-weight: 700; color: #0d2745; margin: 28px 0 12px; }
        .docs-content h2 { font-size: 22px; font-weight: 600; color: #0d2745; margin: 24px 0 10px; border-bottom: 1px solid #e0e0e0; padding-bottom: 8px; }
        .docs-content h3 { font-size: 18px; font-weight: 600; color: #1a5276; margin: 20px 0 8px; }
        .docs-content p { margin: 10px 0; }
        .docs-content ul { margin: 10px 0; padding-left: 24px; }
        .docs-content li { margin: 4px 0; }
        .docs-content li.ordered { list-style: decimal; }
        .docs-content code { background: #e8edf2; color: #1a5276; padding: 2px 6px; border-radius: 4px; font-size: 13px; font-family: monospace; }
        .docs-content pre { background: #0d2745; color: #f0f2f5; padding: 16px; border-radius: 8px; overflow-x: auto; margin: 14px 0; }
        .docs-content pre code { background: transparent; color: #f0f2f5; padding: 0; }
        .docs-content a { color: #3498db; text-decoration: none; }
        .docs-content a:hover { text-decoration: underline; }
        .docs-content blockquote { border-left: 3px solid #3498db; padding-left: 16px; margin: 12px 0; color: #666; }
        .docs-content hr { border: none; border-top: 1px solid #e0e0e0; margin: 20px 0; }
        .docs-content table { border-collapse: collapse; width: 100%; margin: 14px 0; }
        .docs-content td { border: 1px solid #ddd; padding: 8px 12px; }
        .docs-content .docs-component { background: #e8edf2; border-left: 3px solid #3498db; padding: 12px 16px; margin: 12px 0; border-radius: 4px; }
        .docs-content .docs-placeholder { color: #999; font-style: italic; padding: 20px; text-align: center; background: #f5f5f5; border-radius: 8px; }
        .docs-content .param { margin: 8px 0; padding: 8px 12px; background: #f8f9fa; border-radius: 4px; }
      `}</style>
    </div>
  );
}