"""Builds the network → host → port graph consumed by the visualization page."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Host, Port, Scan
from app.schemas import GraphEdge, GraphNode, NetworkGraph

#: Ports per host rendered in the graph. Beyond this the layout is unreadable,
#: and the results table is the better tool for a full-TCP sweep.
MAX_PORTS_PER_HOST = 12


def build_graph(session: Session, scan_id: str | None = None) -> NetworkGraph:
    """Build a graph for one scan, or across all scans when scan_id is None."""
    statement = (
        select(Host)
        .options(selectinload(Host.ports).selectinload(Port.service))
        .order_by(Host.ip_address)
    )
    if scan_id:
        statement = statement.where(Host.scan_id == scan_id)
    else:
        # Across all scans, show only the most recent observation per IP.
        latest_scan = (
            select(Scan.id).order_by(Scan.created_at.desc()).limit(1).scalar_subquery()
        )
        statement = statement.where(Host.scan_id == latest_scan)

    hosts = session.execute(statement).scalars().all()

    root_label = "Network"
    if scan_id:
        scan = session.get(Scan, scan_id)
        if scan is not None:
            root_label = scan.target

    nodes: list[GraphNode] = [GraphNode(id="network", label=root_label, type="network")]
    edges: list[GraphEdge] = []

    seen_ips: set[str] = set()
    for host in hosts:
        if host.ip_address in seen_ips:
            continue
        seen_ips.add(host.ip_address)

        open_ports = [port for port in host.ports if port.state == "open"]
        host_node_id = f"host:{host.ip_address}"
        nodes.append(
            GraphNode(
                id=host_node_id,
                label=host.hostname or host.ip_address,
                type="host",
                ip_address=host.ip_address,
                hostname=host.hostname,
                os_name=host.os_name,
                state=host.state.value,
                open_port_count=len(open_ports),
            )
        )
        edges.append(GraphEdge(source="network", target=host_node_id))

        for port in open_ports[:MAX_PORTS_PER_HOST]:
            service = port.service
            port_node_id = f"port:{host.ip_address}:{port.protocol}:{port.number}"
            nodes.append(
                GraphNode(
                    id=port_node_id,
                    label=f":{port.number}",
                    type="port",
                    ip_address=host.ip_address,
                    port=port.number,
                    protocol=port.protocol,
                    service=service.name if service else None,
                    product=service.product if service else None,
                    version=service.version if service else None,
                )
            )
            edges.append(GraphEdge(source=host_node_id, target=port_node_id))

    return NetworkGraph(scan_id=scan_id, nodes=nodes, edges=edges)
