"use client";

import { Maximize2, Minus, Plus } from "lucide-react";
import { useCallback, useMemo, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { compareIpAddresses } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { GraphNode, NetworkGraph } from "@/types/api";

/**
 * Network → host → port map.
 *
 * A left-to-right tree rather than a force-directed cloud: the relationships
 * here are strictly hierarchical, and a deterministic layout means the same
 * scan always draws the same picture — which matters when you are comparing
 * what you see now against what you saw yesterday.
 *
 * Rendered as plain SVG. A graph library would add a dependency and its own
 * layout opinions for a structure that is three columns deep.
 */

const COLUMN_X = { network: 90, host: 330, port: 610 };
const PORT_SPACING = 30;
const HOST_PADDING = 26;
const MIN_ZOOM = 0.35;
const MAX_ZOOM = 2.5;

interface Positioned {
  node: GraphNode;
  x: number;
  y: number;
}

interface Layout {
  positions: Map<string, Positioned>;
  links: { from: Positioned; to: Positioned }[];
  width: number;
  height: number;
}

function buildLayout(graph: NetworkGraph): Layout {
  const positions = new Map<string, Positioned>();

  const hosts = graph.nodes
    .filter((node) => node.type === "host")
    .sort((a, b) => compareIpAddresses(a.ip_address ?? "", b.ip_address ?? ""));

  const portsByHost = new Map<string, GraphNode[]>();
  for (const node of graph.nodes) {
    if (node.type !== "port" || !node.ip_address) continue;
    const list = portsByHost.get(node.ip_address) ?? [];
    list.push(node);
    portsByHost.set(node.ip_address, list);
  }

  // Each host owns a vertical band tall enough for its own ports, so nothing
  // overlaps regardless of how uneven the port counts are.
  let cursor = HOST_PADDING;
  for (const host of hosts) {
    const ports = (portsByHost.get(host.ip_address ?? "") ?? []).sort(
      (a, b) => (a.port ?? 0) - (b.port ?? 0),
    );
    const bandHeight = Math.max(1, ports.length) * PORT_SPACING;

    const hostY = cursor + bandHeight / 2;
    positions.set(host.id, { node: host, x: COLUMN_X.host, y: hostY });

    ports.forEach((port, index) => {
      positions.set(port.id, {
        node: port,
        x: COLUMN_X.port,
        y: cursor + index * PORT_SPACING + PORT_SPACING / 2,
      });
    });

    cursor += bandHeight + HOST_PADDING;
  }

  const height = Math.max(cursor, 240);
  const root = graph.nodes.find((node) => node.type === "network");
  if (root) {
    positions.set(root.id, { node: root, x: COLUMN_X.network, y: height / 2 });
  }

  const links = graph.edges
    .map((edge) => ({
      from: positions.get(edge.source),
      to: positions.get(edge.target),
    }))
    .filter((link): link is { from: Positioned; to: Positioned } =>
      Boolean(link.from && link.to),
    );

  return { positions, links, width: COLUMN_X.port + 190, height };
}

/** Horizontal cubic bezier — reads as a cable rather than a corner. */
function curve(from: Positioned, to: Positioned): string {
  const midX = (from.x + to.x) / 2;
  return `M ${from.x} ${from.y} C ${midX} ${from.y}, ${midX} ${to.y}, ${to.x} ${to.y}`;
}

export function NetworkGraphView({
  graph,
  onSelectHost,
  selectedHostIp,
}: {
  graph: NetworkGraph;
  onSelectHost: (node: GraphNode | null) => void;
  selectedHostIp: string | null;
}) {
  const layout = useMemo(() => buildLayout(graph), [graph]);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const dragState = useRef<{ x: number; y: number; panX: number; panY: number } | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);

  const reset = useCallback(() => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  }, []);

  function handleWheel(event: React.WheelEvent) {
    if (!event.ctrlKey && !event.metaKey) return; // let the page scroll normally
    event.preventDefault();
    setZoom((current) =>
      Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, current - event.deltaY * 0.002)),
    );
  }

  function handlePointerDown(event: React.PointerEvent) {
    if (event.button !== 0) return;
    dragState.current = { x: event.clientX, y: event.clientY, panX: pan.x, panY: pan.y };
    svgRef.current?.setPointerCapture(event.pointerId);
  }

  function handlePointerMove(event: React.PointerEvent) {
    const drag = dragState.current;
    if (!drag) return;
    setPan({
      x: drag.panX + (event.clientX - drag.x),
      y: drag.panY + (event.clientY - drag.y),
    });
  }

  function handlePointerUp(event: React.PointerEvent) {
    dragState.current = null;
    svgRef.current?.releasePointerCapture(event.pointerId);
  }

  const dimmed = (node: GraphNode) =>
    selectedHostIp !== null &&
    node.type !== "network" &&
    node.ip_address !== selectedHostIp;

  return (
    <div className="relative overflow-hidden rounded-panel border border-border bg-surface-inset">
      <div className="absolute right-3 top-3 z-10 flex flex-col gap-1">
        <Button
          variant="secondary"
          size="icon"
          className="size-7"
          aria-label="Zoom in"
          onClick={() => setZoom((z) => Math.min(MAX_ZOOM, z + 0.2))}
        >
          <Plus className="size-3.5" aria-hidden />
        </Button>
        <Button
          variant="secondary"
          size="icon"
          className="size-7"
          aria-label="Zoom out"
          onClick={() => setZoom((z) => Math.max(MIN_ZOOM, z - 0.2))}
        >
          <Minus className="size-3.5" aria-hidden />
        </Button>
        <Button
          variant="secondary"
          size="icon"
          className="size-7"
          aria-label="Reset view"
          onClick={reset}
        >
          <Maximize2 className="size-3.5" aria-hidden />
        </Button>
      </div>

      <p className="pointer-events-none absolute bottom-3 left-4 z-10 text-xs text-subtle">
        Drag to pan · Ctrl+scroll to zoom · click a host for detail
      </p>

      <svg
        ref={svgRef}
        role="img"
        aria-label={`Network map: ${layout.positions.size} nodes`}
        viewBox={`0 0 ${layout.width} ${layout.height}`}
        className="h-[32rem] w-full cursor-grab touch-none active:cursor-grabbing"
        onWheel={handleWheel}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerLeave={handlePointerUp}
      >
        <g transform={`translate(${pan.x} ${pan.y}) scale(${zoom})`}>
          {layout.links.map((link, index) => (
            <path
              key={index}
              d={curve(link.from, link.to)}
              fill="none"
              stroke="currentColor"
              strokeWidth={1}
              className={cn(
                "text-border-strong transition-opacity",
                dimmed(link.to.node) ? "opacity-25" : "opacity-100",
              )}
            />
          ))}

          {[...layout.positions.values()].map(({ node, x, y }) => {
            if (node.type === "network") {
              return (
                <g key={node.id} transform={`translate(${x} ${y})`}>
                  <rect
                    x={-58}
                    y={-17}
                    width={116}
                    height={34}
                    rx={6}
                    className="fill-surface-raised stroke-border-strong"
                    strokeWidth={1}
                  />
                  <text
                    textAnchor="middle"
                    dy="0.32em"
                    className="fill-foreground text-[11px] font-medium"
                    style={{ fontFamily: "var(--font-mono)" }}
                  >
                    {truncate(node.label, 14)}
                  </text>
                </g>
              );
            }

            if (node.type === "host") {
              const selected = node.ip_address === selectedHostIp;
              return (
                <g
                  key={node.id}
                  transform={`translate(${x} ${y})`}
                  tabIndex={0}
                  role="button"
                  aria-label={`Host ${node.ip_address}, ${node.open_port_count} open port${
                    node.open_port_count === 1 ? "" : "s"
                  }`}
                  aria-pressed={selected}
                  className="cursor-pointer outline-none"
                  onClick={() => onSelectHost(selected ? null : node)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      onSelectHost(selected ? null : node);
                    }
                  }}
                >
                  <rect
                    x={-82}
                    y={-19}
                    width={164}
                    height={38}
                    rx={6}
                    className={cn(
                      "transition-all",
                      selected
                        ? "fill-primary-subtle stroke-primary"
                        : "fill-surface stroke-border-strong hover:stroke-subtle",
                      dimmed(node) && "opacity-35",
                    )}
                    strokeWidth={selected ? 1.5 : 1}
                  />
                  <circle
                    cx={-68}
                    cy={0}
                    r={3}
                    className={node.state === "up" ? "fill-success" : "fill-subtle"}
                  />
                  <text
                    x={-58}
                    dy="-0.15em"
                    className="fill-foreground text-[11px]"
                    style={{ fontFamily: "var(--font-mono)" }}
                  >
                    {truncate(node.ip_address ?? node.label, 17)}
                  </text>
                  <text x={-58} dy="1.15em" className="fill-subtle text-[9px]">
                    {node.open_port_count ?? 0} open
                    {node.os_name ? ` · ${truncate(node.os_name, 14)}` : ""}
                  </text>
                </g>
              );
            }

            return (
              <g
                key={node.id}
                transform={`translate(${x} ${y})`}
                className={cn("transition-opacity", dimmed(node) && "opacity-30")}
              >
                <rect
                  x={-6}
                  y={-11}
                  width={150}
                  height={22}
                  rx={4}
                  className="fill-surface stroke-border"
                  strokeWidth={1}
                />
                <text
                  x={4}
                  dy="0.32em"
                  className="fill-success text-[10px]"
                  style={{ fontFamily: "var(--font-mono)" }}
                >
                  {node.port}
                </text>
                <text x={44} dy="0.32em" className="fill-muted text-[10px]">
                  {truncate(node.service ?? "unknown", 15)}
                </text>
                <title>
                  {node.port}/{node.protocol}
                  {node.service ? ` — ${node.service}` : ""}
                  {node.product ? ` (${node.product}${node.version ? ` ${node.version}` : ""})` : ""}
                </title>
              </g>
            );
          })}
        </g>
      </svg>
    </div>
  );
}

function truncate(value: string, max: number): string {
  return value.length > max ? `${value.slice(0, max - 1)}…` : value;
}
