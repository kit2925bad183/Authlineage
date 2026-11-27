import React, { useEffect, useState, useMemo } from "react";
import { api } from "../services/api";
import { Project } from "../types";
import { Card, Badge, Button } from "../components/ui";
import { Icon3D } from "../components/icons3d/Icon3D";
import { NavTab } from "../components/Sidebar";
import { Download, ArrowLeft, Search, Layers, Share2 } from "lucide-react";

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

const NODE_COLORS: Record<string, { bg: string; border: string; text: string; dot: string }> = {
  project: { bg: "bg-blue-50", border: "border-blue-200", text: "text-blue-700", dot: "bg-blue-500" },
  release: { bg: "bg-purple-50", border: "border-purple-200", text: "text-purple-700", dot: "bg-purple-500" },
  route: { bg: "bg-sky-50", border: "border-sky-200", text: "text-sky-700", dot: "bg-sky-500" },
  resource: { bg: "bg-emerald-50", border: "border-emerald-200", text: "text-emerald-700", dot: "bg-emerald-500" },
  principal: { bg: "bg-indigo-50", border: "border-indigo-200", text: "text-indigo-700", dot: "bg-indigo-500" },
  finding: { bg: "bg-rose-50", border: "border-rose-200", text: "text-rose-700", dot: "bg-rose-500" },
  evidence: { bg: "bg-amber-50", border: "border-amber-200", text: "text-amber-800", dot: "bg-amber-500" },
  policy: { bg: "bg-teal-50", border: "border-teal-200", text: "text-teal-800", dot: "bg-teal-500" },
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
      setError(err.message || "Failed to load authorization relationship graph");
    } finally {
      setLoading(false);
    }
  };

  const toggleNodeType = (type: string) => {
    setSelectedNodeTypes((prev) => ({ ...prev, [type]: !prev[type] }));
  };

  const filteredNodes = useMemo(() => {
    if (!graphData) return [];
    const q = (searchFilter || "").toLowerCase();
    return graphData.nodes.filter((node) => {
      const typeMatch = selectedNodeTypes[node.type] !== false;
      const searchMatch =
        !q ||
        (node.label || "").toLowerCase().includes(q) ||
        (node.id || "").toLowerCase().includes(q);
      return typeMatch && searchMatch;
    });
  }, [graphData, selectedNodeTypes, searchFilter]);

  const filteredEdges = useMemo(() => {
    if (!graphData) return [];
    const validNodeIds = new Set(filteredNodes.map((n) => n.id));
    return graphData.edges.filter(
      (edge) => validNodeIds.has(edge.source) && validNodeIds.has(edge.target)
    );
  }, [graphData, filteredNodes]);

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
    <div className="space-y-6 animate-fade-in">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-6 sm:p-8 text-white shadow-xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4 sm:gap-5">
            <div className="shrink-0 p-2.5 rounded-2xl bg-white/10 border border-white/20">
              <Icon3D name="routes" size={48} />
            </div>
            <div>
              <div className="flex items-center gap-2.5 mb-1 flex-wrap">
                <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">Authorization Relationship Graph</h1>
                <Badge variant="primary" size="sm">Phase 15 Active</Badge>
              </div>
              <p className="text-slate-300 max-w-2xl text-xs sm:text-sm leading-relaxed">
                Interactive multi-layered topology connecting Applications, Releases, Routes, Resources, Principals, Policies, Findings, and Evidence.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0 flex-wrap">
            <select
              value={selectedProjectId}
              onChange={(e) => setSelectedProjectId(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-white text-xs font-semibold rounded-lg px-3 py-2 outline-none focus:ring-2 focus:ring-brand-primary"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>

            <Button variant="outline" size="sm" onClick={handleExportJSON} className="text-white border-slate-700 hover:bg-slate-800">
              <Download className="w-3.5 h-3.5 mr-1.5" />
              Export JSON
            </Button>

            {onNavigate && (
              <Button variant="primary" size="sm" onClick={() => onNavigate("intelligence")}>
                <ArrowLeft className="w-3.5 h-3.5 mr-1.5" />
                Intelligence
              </Button>
            )}
          </div>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-rose-50 border border-rose-200 rounded-xl text-rose-800 text-xs">
          {error}
        </div>
      )}

      {/* Metrics Bar */}
      {graphData?.metrics && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 sm:gap-4">
          <Card className="p-4 flex flex-col justify-between">
            <div className="text-[11px] font-mono uppercase font-bold text-slate-400">Total Nodes</div>
            <div className="text-2xl font-bold font-mono text-slate-900 mt-1">{graphData.metrics.node_count}</div>
          </Card>
          <Card className="p-4 flex flex-col justify-between">
            <div className="text-[11px] font-mono uppercase font-bold text-slate-400">Total Edges</div>
            <div className="text-2xl font-bold font-mono text-slate-900 mt-1">{graphData.metrics.edge_count}</div>
          </Card>
          <Card className="p-4 flex flex-col justify-between">
            <div className="text-[11px] font-mono uppercase font-bold text-emerald-600">Verified Edges</div>
            <div className="text-2xl font-bold font-mono text-emerald-600 mt-1">{graphData.metrics.verified_edges}</div>
          </Card>
          <Card className="p-4 flex flex-col justify-between">
            <div className="text-[11px] font-mono uppercase font-bold text-amber-600">Inferred Edges</div>
            <div className="text-2xl font-bold font-mono text-amber-600 mt-1">{graphData.metrics.inferred_edges}</div>
          </Card>
          <Card className="p-4 flex flex-col justify-between col-span-2 sm:col-span-1">
            <div className="text-[11px] font-mono uppercase font-bold text-brand-primary">Graph Density</div>
            <div className="text-2xl font-bold font-mono text-brand-primary mt-1">{graphData.metrics.density}</div>
          </Card>
        </div>
      )}

      {/* Main View: Graph Area + Side Details Drawer */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Graph Display & Filter Controls (8 cols) */}
        <div className="lg:col-span-8 space-y-4">
          {/* Filter Pills */}
          <Card className="p-4 space-y-3">
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
              <div className="relative w-full sm:w-64">
                <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
                <input
                  type="text"
                  placeholder="Search nodes by label or ID..."
                  value={searchFilter}
                  onChange={(e) => setSearchFilter(e.target.value)}
                  className="w-full bg-slate-50 border border-slate-200 text-slate-800 text-xs rounded-lg pl-8 pr-3 py-1.5 outline-none focus:ring-1 focus:ring-brand-primary"
                />
              </div>

              <div className="flex items-center gap-4 text-xs font-medium">
                <span className="flex items-center gap-1.5 text-slate-600">
                  <span className="w-3 h-0.5 bg-emerald-500 rounded"></span> Verified Edge
                </span>
                <span className="flex items-center gap-1.5 text-slate-600">
                  <span className="w-3 h-0.5 border-t border-dashed border-amber-500"></span> Inferred Edge
                </span>
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5 pt-2 border-t border-slate-100">
              {Object.keys(NODE_COLORS).map((type) => {
                const isSelected = selectedNodeTypes[type];
                const cfg = NODE_COLORS[type];
                return (
                  <button
                    key={type}
                    type="button"
                    onClick={() => toggleNodeType(type)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-semibold border transition-all cursor-pointer flex items-center gap-1.5 ${
                      isSelected
                        ? `${cfg.bg} ${cfg.border} ${cfg.text} shadow-xs font-bold`
                        : "bg-slate-50 border-slate-200 text-slate-400 opacity-60"
                    }`}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full ${isSelected ? cfg.dot : "bg-slate-400"}`} />
                    <span>{(type || "").toUpperCase()}</span>
                  </button>
                );
              })}
            </div>
          </Card>

          {/* Interactive Node Matrix Visualizer */}
          <Card className="p-5 min-h-[480px] flex flex-col justify-between">
            <div className="space-y-4">
              <div className="text-xs text-slate-500 flex items-center justify-between pb-2 border-b border-slate-100">
                <span>Showing <b>{filteredNodes.length}</b> nodes across <b>{filteredEdges.length}</b> relationships</span>
                <span className="font-mono text-[11px] text-brand-primary font-bold">Interactive Topology Matrix</span>
              </div>

              {/* Grouped Nodes Display by Type */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-h-[500px] overflow-y-auto pr-1">
                {Object.keys(NODE_COLORS).map((type) => {
                  const typeNodes = filteredNodes.filter((n) => n.type === type);
                  if (typeNodes.length === 0) return null;
                  const cfg = NODE_COLORS[type];

                  return (
                    <div key={type} className="p-3 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                      <div className="flex items-center justify-between text-xs font-bold text-slate-700">
                        <span className="uppercase tracking-wider flex items-center gap-1.5">
                          <span className={`w-2 h-2 rounded-full ${cfg.dot}`} />
                          {type}
                        </span>
                        <span className="font-mono text-[11px] px-1.5 py-0.2 rounded bg-white border border-slate-200 text-slate-600">
                          {typeNodes.length}
                        </span>
                      </div>

                      <div className="space-y-1.5 max-h-36 overflow-y-auto pr-0.5">
                        {typeNodes.map((node) => {
                          const isSelected = selectedNode?.id === node.id;
                          return (
                            <div
                              key={node.id}
                              onClick={() => setSelectedNode(node)}
                              className={`p-2 rounded-lg text-xs font-mono cursor-pointer border transition-all ${
                                isSelected
                                  ? "bg-white border-brand-primary text-brand-primary shadow-xs font-bold ring-1 ring-brand-primary"
                                  : "bg-white border-slate-200 hover:border-slate-300 text-slate-700"
                              }`}
                            >
                              <div className="truncate font-semibold">{node.label}</div>
                              <div className="text-[10px] text-slate-400 truncate mt-0.5">{node.id}</div>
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
              <div className="mt-4 pt-3.5 border-t border-slate-100 text-xs space-y-2">
                <span className="font-bold text-slate-800">
                  Direct Lineage for `{selectedNode.label}`:
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {filteredEdges
                    .filter((e) => e.source === selectedNode.id || e.target === selectedNode.id)
                    .map((edge) => {
                      const otherId = edge.source === selectedNode.id ? edge.target : edge.source;
                      const otherNode = graphData?.nodes.find((n) => n.id === otherId);
                      return (
                        <div
                          key={edge.id}
                          onClick={() => otherNode && setSelectedNode(otherNode)}
                          className={`px-2.5 py-1 rounded-lg cursor-pointer border text-xs flex items-center gap-1.5 transition-colors ${
                            edge.type === "verified"
                              ? "bg-emerald-50 border-emerald-200 text-emerald-800 hover:bg-emerald-100"
                              : "bg-amber-50 border-amber-200 text-amber-800 hover:bg-amber-100"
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

        {/* Selected Node Details Drawer (4 cols) */}
        <div className="lg:col-span-4 space-y-4">
          <Card className="p-5 space-y-4">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2 border-b border-slate-100 pb-3">
              <Layers className="w-4 h-4 text-brand-primary" />
              Node Inspector
            </h2>

            {selectedNode ? (
              <div className="space-y-3.5 text-xs">
                <div>
                  <div className="text-[11px] font-bold uppercase font-mono text-slate-400 mb-1">Entity Type</div>
                  <Badge variant="primary" size="sm">
                    {(selectedNode?.type || "").toUpperCase()}
                  </Badge>
                </div>

                <div>
                  <div className="text-[11px] font-bold uppercase font-mono text-slate-400 mb-1">Identifier</div>
                  <div className="font-mono text-slate-800 p-2 bg-slate-50 rounded-lg border border-slate-200 truncate select-all">
                    {selectedNode.id}
                  </div>
                </div>

                <div>
                  <div className="text-[11px] font-bold uppercase font-mono text-slate-400 mb-1">Display Label</div>
                  <div className="text-slate-900 font-bold text-sm">{selectedNode.label}</div>
                </div>

                <div>
                  <div className="text-[11px] font-bold uppercase font-mono text-slate-400 mb-1">Metadata Properties</div>
                  <pre className="p-2.5 bg-slate-900 text-slate-100 rounded-lg border border-slate-800 font-mono text-[11px] overflow-x-auto max-h-56 leading-relaxed">
                    {JSON.stringify(selectedNode.properties, null, 2)}
                  </pre>
                </div>

                {selectedNode.type === "finding" && (
                  <Button
                    variant="primary"
                    className="w-full mt-3"
                    onClick={() => {
                      const fid = selectedNode.properties.id || selectedNode.id.replace("finding:", "");
                      if (onNavigate) {
                        onNavigate("investigation_workspace", fid);
                      }
                    }}
                  >
                    Open in Workspace
                  </Button>
                )}
              </div>
            ) : (
              <p className="text-xs text-slate-400 italic">Select any node on the left to inspect properties.</p>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};
