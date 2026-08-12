import { ArrowUpRight, FileText, Scale, ShieldCheck, Users } from "lucide-react";
import Link from "next/link";

import { PageHeader, SectionHeading } from "@/components/page-header";
import { Card, CardContent } from "@/components/ui/card";
import {
  CONTRIBUTING_URL,
  GITHUB_ISSUES_URL,
  GITHUB_URL,
  LICENSE_URL,
  SECURITY_URL,
} from "@/lib/constants";

export const metadata = { title: "About" };

/**
 * The product page, kept inside the app rather than on a public site.
 *
 * NetScope is distributed as a repository you clone and run, so the README is
 * the landing page. This is the in-app equivalent: what the tool does, how the
 * pipeline works, and where the project lives.
 */
export default function AboutPage() {
  return (
    <>
      <PageHeader
        eyebrow="About"
        title="NetScope"
        description="Open-source network reconnaissance and visualization. Self-hosted, offline, and built as a layer over nmap rather than a replacement for it."
      />

      <div className="space-y-6">
        <section>
          <SectionHeading>How a scan works</SectionHeading>
          <Card>
            <CardContent className="space-y-4">
              <ol className="space-y-3">
                {[
                  {
                    step: "Target validation",
                    body: "Your input must parse as an IP address, CIDR range, or hostname, and must pass policy checks for range size and any configured network allowlist. Nothing else reaches the scanner.",
                  },
                  {
                    step: "Argument construction",
                    body: "The profile you picked is turned into an nmap argument list built from literals in the source. There is no free-text argument field anywhere in the application.",
                  },
                  {
                    step: "Execution",
                    body: "nmap runs as a subprocess with an argument array — never a shell — under a wall-clock timeout, with stdout and stderr captured.",
                  },
                  {
                    step: "Parsing",
                    body: "Results come from nmap's XML output, parsed structurally with defusedxml. Terminal output is never scraped.",
                  },
                  {
                    step: "Storage",
                    body: "Hosts, ports and services are written to a local SQLite database. Nothing is uploaded, and NetScope makes no outbound requests of its own.",
                  },
                ].map((item, index) => (
                  <li key={item.step} className="flex gap-3.5">
                    <span className="data flex size-6 shrink-0 items-center justify-center rounded-full border border-border text-xs text-subtle">
                      {index + 1}
                    </span>
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-foreground">{item.step}</p>
                      <p className="mt-0.5 text-[13px] leading-relaxed text-muted">
                        {item.body}
                      </p>
                    </div>
                  </li>
                ))}
              </ol>
            </CardContent>
          </Card>
        </section>

        <section>
          <SectionHeading>Scope</SectionHeading>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardContent>
                <p className="eyebrow mb-2.5">What NetScope does</p>
                <ul className="space-y-1.5 text-[13px] leading-relaxed text-muted">
                  <li>Runs nmap host discovery, port scanning and version detection.</li>
                  <li>Parses results into hosts, ports and services you can search and sort.</li>
                  <li>Draws the host/service relationship as an interactive map.</li>
                  <li>Keeps scan history so you can diff one scan against another.</li>
                  <li>Exports JSON, CSV, HTML and PDF reports.</li>
                </ul>
              </CardContent>
            </Card>

            <Card>
              <CardContent>
                <p className="eyebrow mb-2.5">What it deliberately does not do</p>
                <ul className="space-y-1.5 text-[13px] leading-relaxed text-muted">
                  <li>No exploitation, payloads or post-exploitation tooling.</li>
                  <li>No credential attacks or brute forcing.</li>
                  <li>
                    No detection-evasion options — decoys, source spoofing, packet
                    fragmentation and the paranoid timing templates are not exposed and
                    are blocked in the argument builder.
                  </li>
                  <li>No vulnerability claims. Exposure observations describe what was seen, not what is exploitable.</li>
                  <li>No telemetry, analytics, accounts or cloud services.</li>
                </ul>
              </CardContent>
            </Card>
          </div>
        </section>

        <section>
          <SectionHeading>Responsible use</SectionHeading>
          <Card>
            <CardContent className="flex gap-3.5">
              <ShieldCheck className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
              <div className="space-y-2 text-[13px] leading-relaxed text-muted">
                <p>
                  Port scanning a system you do not own or have written permission to
                  test is illegal in many jurisdictions, regardless of intent or whether
                  any damage occurs.
                </p>
                <p>
                  NetScope is built for your own machines and networks, lab environments
                  you control, and CTF or training targets whose rules explicitly permit
                  scanning. Confirm you have authorization before every scan — the
                  checkbox on the scan form is recorded for exactly that reason.
                </p>
              </div>
            </CardContent>
          </Card>
        </section>

        <section>
          <SectionHeading>Project</SectionHeading>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <ProjectLink
              href={GITHUB_URL}
              icon={ArrowUpRight}
              title="Source"
              description="Browse the code on GitHub"
            />
            <ProjectLink
              href={CONTRIBUTING_URL}
              icon={Users}
              title="Contributing"
              description="Development setup and conventions"
            />
            <ProjectLink
              href={SECURITY_URL}
              icon={ShieldCheck}
              title="Security policy"
              description="How to report a vulnerability"
            />
            <ProjectLink
              href={LICENSE_URL}
              icon={Scale}
              title="MIT licence"
              description="Free to use, modify and redistribute"
            />
          </div>
        </section>

        <p className="text-xs leading-relaxed text-subtle">
          Found a bug or have an idea?{" "}
          <a
            href={GITHUB_ISSUES_URL}
            target="_blank"
            rel="noreferrer noopener"
            className="text-primary hover:underline"
          >
            Open an issue
          </a>
          . Configuration for this instance is on the{" "}
          <Link href="/settings" className="text-primary hover:underline">
            Settings
          </Link>{" "}
          page.
        </p>
      </div>
    </>
  );
}

function ProjectLink({
  href,
  icon: Icon,
  title,
  description,
}: {
  href: string;
  icon: typeof FileText;
  title: string;
  description: string;
}) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer noopener"
      className="group rounded-panel border border-border bg-surface p-4 transition-colors hover:border-border-strong"
    >
      <Icon className="size-4 text-subtle transition-colors group-hover:text-primary" aria-hidden />
      <p className="mt-2.5 text-sm font-medium text-foreground">{title}</p>
      <p className="mt-0.5 text-xs text-muted">{description}</p>
    </a>
  );
}
