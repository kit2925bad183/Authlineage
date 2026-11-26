import React, { useEffect, useState, useMemo } from "react";
import { api } from "../services/api";
import { Project } from "../types";
import { Card } from "../components/Card";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Icon3D } from "../components/icons3d/Icon3D";
import { NavTab } from "../components/Sidebar";

interface GraphNode {
  id: string;
  type: string;
  label: string;
  properties: Record<string, any>;
}

interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type: string; // verified, inferred
  relation: string;
  properties?: Record<string, any>;
}

interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  metrics: {
    node_count: number;
    edge_count: number;
    density: number;
    verified_edges: number;
    inferred_edges: number;
  };
}

const NODE_COLORS: Record<string, { bg: string; border: string; text: string }> = {
  project: { bg: "bg-blue-900/40", border: "border-blue-500", text: "text-blue-300" },
  release: { bg: "bg-purple-900/40", border: "border-purple-500", text: "text-purple-300" },
  route: { bg: "bg-cyan-900/40", border: "border-cyan-500", text: "text-cyan-300" },
  resource: { bg: "bg-emerald-900/40", border: "border-emerald-500", text: "text-emerald-300" },
  principal: { bg: "bg-indigo-900/40", border: "border-indigo-500", text: "text-indigo-300" },
  finding: { bg: "bg-rose-900/40", border: "border-rose-500", text: "text-rose-300" },
  evidence: { bg: "bg-amber-900/40", border: "border-amber-500", text: "text-amber-300" },
  policy: { bg: "bg-teal-900/40", border: "border-teal-500", text: "text-teal-300" },
};

interface AuthorizationGraphPageProps {
  selectedProject?: Project | null;
  onNavigate?: (tab: NavTab, findingId?: string) => void;
}

export const AuthorizationGraphPage: React.FC<AuthorizationGraphPageProps> = ({
  selectedProject,
  onNavigate,
}) => {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>(selectedProject?.id || "");
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [selectedNodeTypes, setSelectedNodeTypes] = useState<Record<string, boolean>>({
    project: true,
    release: true,
    route: true,
    resource: true,
    principal: true,
    finding: true,
    evidence: true,
    policy: true,
  });
  const [searchFilter, setSearchFilter] = useState<string>("");
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);

  useEffect(() => {
    loadProjects();
  }, []);

  useEffect(() => {
    if (selectedProject?.id) {
      setSelectedProjectId(selectedProject.id);
    }
  }, [selectedProject]);

  useEffect(() => {
    if (selectedProjectId) {
      loadGraph(selectedProjectId);
    }
  }, [selectedProjectId]);

  const loadProjects = async () => {
    try {
      setLoading(true);
      const projs = await api.getProjects();
      setProjects(projs);
      if (projs.length > 0 && !selectedProjectId) {
        setSelectedProjectId(projs[0].id);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load projects");
    } finally {
      setLoading(false);
    }
  };

  const loadGraph = async (projectId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await api.getIntelligenceGraph(projectId);
      setGraphData(data);
      if (data.nodes.length > 0) {
        setSelectedNode(data.nodes[0]);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load relationship graph");
    } finally {
      setLoading(false);
    }
  };

  const toggleNodeType = (type: string) => {
    setSelectedNodeTypes((prev) => ({ ...prev, [type]: !prev[type] }));
  };

  const filteredNodes = useMemo(() => {
    if (!graphData) return [];
    return graphData.nodes.filter((node) => {
      if (!selectedNodeTypes[node.type]) return false;
      if (searchFilter && !node.label.toLowerCase().includes(searchFilter.toLowerCase())) {
        return false;
      }
      return true;
    });
  }, [graphData, selectedNodeTypes, searchFilter]);

  const filteredNodeIds = useMemo(() => new Set(filteredNodes.map((n) => n.id)), [filteredNodes]);

  const filteredEdges = useMemo(() => {
    if (!graphData) return [];
    return graphData.edges.filter(
      (edge) => filteredNodeIds.has(edge.source) && filteredNodeIds.has(edge.target)
    );
  }, [graphData, filteredNodeIds]);

  const handleExportJSON = () => {
    if (!graphData) return;
    const blob = new Blob([JSON.stringify(graphData, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `auth-graph-${selectedProjectId}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-cyber-border pb-6">
        <div>
          <div className="flex items-center gap-3">
            <Icon3D name="routes" size={36} />
            <h1 className="text-3xl font-extrabold tracking-tight text-cyber-text">
              Authorization Relationship Graph
            </h1>
          </div>
          <p className="mt-1 text-sm text-cyber-muted max-w-2xl">
            Interactive multi-layered graph connecting Applications, Releases, Routes, Resources, Principals, Policies, Findings, and Evidence.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
            className="bg-cyber-surface border border-cyber-border text-cyber-text text-sm rounded-lg px-4 py-2 outline-none focus:ring-cyber-primary"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>

          <Button variant="outline" onClick={handleExportJSON}>
            Export JSON
          </Button>

          <Button variant="primary" onClick={() => onNavigate && onNavigate("intelligence")}>
            Back to Dashboard
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-900/20 border border-red-500/50 rounded-lg text-red-300 text-sm">
          {error}
        </div>
      )}

      {/* Metrics Bar */}
      {graphData?.metrics && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <Card className="p-3 bg-cyber-surface border-cyber-border">
            <div className="text-xs text-cyber-muted">Total Nodes</div>
            <div className="text-xl font-bold text-cyber-text">{graphData.metrics.node_count}</div>
          </Card>
          <Card className="p-3 bg-cyber-surface border-cyber-border">
            <div className="text-xs text-cyber-muted">Total Edges</div>
            <div className="text-xl font-bold text-cyber-text">{graphData.metrics.edge_count}</div>
          </Card>
          <Card className="p-3 bg-cyber-surface border-cyber-border">
            <div className="text-xs text-cyber-muted">Verified Edges</div>
            <div className="text-xl font-bold text-emerald-400">{graphData.metrics.verified_edges}</div>
          </Card>
          <Card className="p-3 bg-cyber-surface border-cyber-border">
            <div className="text-xs text-cyber-muted">Inferred Edges</div>
            <div className="text-xl font-bold text-amber-400">{graphData.metrics.inferred_edges}</div>
          </Card>
          <Card className="p-3 bg-cyber-surface border-cyber-border">
            <div className="text-xs text-cyber-muted">Graph Density</div>
            <div className="text-xl font-bold text-cyan-400">{graphData.metrics.density}</div>
          </Card>
        </div>
      )}

      {/* Main View: Graph Area + Side Details Drawer */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Graph Display & Filter Controls */}
        <div className="lg:col-span-2 space-y-4">
          {/* Filter Pills */}
          <Card className="p-4 bg-cyber-surface border-cyber-border space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <input
                type="text"
                placeholder="Search nodes..."
                value={searchFilter}
                onChange={(e) => setSearchFilter(e.target.value)}
                className="bg-cyber-bg border border-cyber-border text-cyber-text text-xs rounded px-3 py-1.5 outline-none focus:border-cyber-primary"
              />

              <div className="flex items-center gap-4 text-xs">
                <span className="flex items-center gap-1.5 text-cyber-muted">
                  <span className="w-4 h-0.5 bg-emerald-400 inline-block"></span> Verified
                </span>
                <span className="flex items-center gap-1.5 text-cyber-muted">
                  <span className="w-4 h-0.5 border-t border-dashed border-amber-400 inline-block"></span> Inferred
                </span>
              </div>
            </div>

            <div className="flex flex-wrap gap-2 pt-2 border-t border-cyber-border/40">
              {Object.keys(NODE_COLORS).map((type) => {
                const isSelected = selectedNodeTypes[type];
                return (
                  <button
                    key={type}
                    onClick={() => toggleNodeType(type)}
                    className={`px-2.5 py-1 rounded text-xs font-medium border transition-colors cursor-pointer ${
                      isSelected
                        ? `${NODE_COLORS[type].bg} ${NODE_COLORS[type].border} ${NODE_COLORS[type].text}`
                        : "bg-cyber-bg/40 border-cyber-border/40 text-cyber-muted opacity-50"
                    }`}
                  >
                    {type.toUpperCase()}
                  </button>
                );
              })}
            </div>
          </Card>

          {/* Interactive Node Matrix Visualizer */}
          <Card className="p-6 bg-cyber-bg/90 border-cyber-border min-h-[500px] flex flex-col justify-between">
            <div className="space-y-4">
              <div className="text-xs text-cyber-muted flex items-center justify-between">
                <span>Showing {filteredNodes.length} active nodes across {filteredEdges.length} connections</span>
                <span className="font-mono text-[11px] text-cyber-primary">Interactive Topology View</span>
              </div>

              {/* Grouped Nodes Display by Type */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-h-[550px] overflow-y-auto pr-2">
                {Object.keys(NODE_COLORS).map((type) => {
                  const typeNodes = filteredNodes.filter((n) => n.type === type);
                  if (typeNodes.length === 0) return null;

                  return (
                    <div key={type} className="p-3 rounded-lg bg-cyber-surface/60 border border-cyber-border/60 space-y-2">
                      <div className="flex items-center justify-between text-xs font-bold text-cyber-muted">
                        <span className="uppercase tracking-wider">{type}</span>
                        <span className="font-mono">{typeNodes.length}</span>
                      </div>

                      <div className="space-y-1.5 max-h-40 overflow-y-auto">
                        {typeNodes.map((node) => {
                          const isSelected = selectedNode?.id === node.id;
                          return (
                            <div
                              key={node.id}
                              onClick={() => setSelectedNode(node)}
                              className={`p-2 rounded text-xs font-mono cursor-pointer border transition-all ${
                                isSelected
                                  ? "bg-cyber-primary/20 border-cyber-primary text-cyber-primary shadow-sm"
                                  : "bg-cyber-bg/60 border-cyber-border/40 hover:border-cyber-border text-cyber-text"
                              }`}
                            >
                              <div className="truncate font-semibold">{node.label}</div>
                              <div className="text-[10px] text-cyber-muted truncate">{node.id}</div>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Edge Connections List for Selected Node */}
            {selectedNode && (
              <div className="mt-4 pt-4 border-t border-cyber-border text-xs space-y-2">
                <span className="font-semibold text-cyber-text">
                  Direct Connections for `{selectedNode.label}`:
                </span>
                <div className="flex flex-wrap gap-2">
                  {filteredEdges
                    .filter((e) => e.source === selectedNode.id || e.target === selectedNode.id)
                    .map((edge) => {
                      const otherId = edge.source === selectedNode.id ? edge.target : edge.source;
                      const otherNode = graphData?.nodes.find((n) => n.id === otherId);
                      return (
                        <div
                          key={edge.id}
                          onClick={() => otherNode && setSelectedNode(otherNode)}
                          className={`px-2.5 py-1 rounded cursor-pointer border text-xs flex items-center gap-1.5 ${
                            edge.type === "verified"
                              ? "bg-emerald-900/20 border-emerald-500/40 text-emerald-300"
                              : "bg-amber-900/20 border-amber-500/40 text-amber-300"
                          }`}
                        >
                          <span className="font-bold">{edge.relation}:</span>
                          <span className="truncate max-w-[150px]">{otherNode?.label || otherId}</span>
                        </div>
                      );
                    })}
                </div>
              </div>
            )}
          </Card>
        </div>

        {/* Selected Node Details Drawer */}
        <div className="space-y-4">
          <Card className="p-6 bg-cyber-surface border-cyber-border space-y-4">
            <h2 className="text-lg font-bold text-cyber-text flex items-center gap-2 border-b border-cyber-border pb-3">
              <Icon3D name="code" size={20} />
              Node Inspector
            </h2>

            {selectedNode ? (
              <div className="space-y-4 text-xs">
                <div className="mt-1">
                  <div className="text-cyber-muted">Type</div>
                  <Badge variant="info">
                    {selectedNode.type.toUpperCase()}
                  </Badge>
                </div>

                <div>
                  <div className="text-cyber-muted">Identifier</div>
                  <div className="font-mono text-cyber-text mt-1 p-2 bg-cyber-bg rounded border border-cyber-border truncate">
                    {selectedNode.id}
                  </div>
                </div>

                <div>
                  <div className="text-cyber-muted">Label</div>
                  <div className="text-cyber-text font-bold text-sm mt-1">{selectedNode.label}</div>
                </div>

                <div>
                  <div className="text-cyber-muted">Properties</div>
                  <pre className="mt-1 p-3 bg-cyber-bg rounded border border-cyber-border font-mono text-[11px] text-cyber-muted overflow-x-auto max-h-60">
                    {JSON.stringify(selectedNode.properties, null, 2)}
                  </pre>
                </div>

                {selectedNode.type === "finding" && (
                  <Button
                    variant="primary"
                    className="w-full mt-4"
                    onClick={() => {
                      const fid = selectedNode.properties.id || selectedNode.id.replace("finding:", "");
                      if (onNavigate) {
                        onNavigate("investigation_workspace", fid);
                      }
                    }}
                  >
                    Open in Investigation Workspace
                  </Button>
                )}
              </div>
            ) : (
              <p className="text-sm text-cyber-muted italic">Click on any node to inspect its attributes.</p>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};
