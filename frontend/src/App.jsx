
import { useCallback, useEffect, useMemo, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Html, Line, Stars } from "@react-three/drei";
import {
  Activity, AlertTriangle, ArrowDown, ArrowUpRight, BrainCircuit,
  CheckCircle2, ChevronRight, Clock3, Code2, FileCode2, Folder,
  GitBranch, Layers3, Network, RefreshCw, Search, Server,
  ShieldCheck, Terminal, ScanSearch, X, Sparkles, Workflow,
  Zap
} from "lucide-react";
import "./App.css";

const API = "/api";

const DEFAULT_PROJECT_PATH =
  String.raw`C:\Users\HP\OneDrive\photos from 2022 to 2024\Documents\SentinelOps-AI`;

const STAR_COUNT = 42;

function CosmicBackground() {
  const particles = useMemo(
    () => Array.from({ length: STAR_COUNT }, (_, i) => ({
      left: `${(i * 37.71) % 100}%`,
      top: `${(i * 61.13) % 100}%`,
      delay: `${(i % 13) * -0.7}s`,
      duration: `${5 + (i % 8)}s`,
      size: `${1 + (i % 3)}px`,
    })),
    []
  );

  return (
    <div className="cosmos-background" aria-hidden="true">
      <div className="cosmos-nebula nebula-one" />
      <div className="cosmos-nebula nebula-two" />
      <div className="cosmos-nebula nebula-three" />
      <div className="cosmos-grid" />
      <div className="cosmos-star-layer star-layer-one" />
      <div className="cosmos-star-layer star-layer-two" />
      <div className="cosmos-star-layer star-layer-three" />

      {particles.map((particle, index) => (
        <span
          key={index}
          className="cosmos-particle"
          style={{
            left: particle.left,
            top: particle.top,
            animationDelay: particle.delay,
            animationDuration: particle.duration,
            width: particle.size,
            height: particle.size,
          }}
        />
      ))}

      {[1, 2, 3, 4, 5].map((number) => (
        <div
          key={number}
          className={`shooting-star shooting-star-${number}`}
        />
      ))}

      <div className="cosmos-vignette" />
    </div>
  );
}

function getInvestigationData(result) {
  const investigation = result?.current_investigation || {};

  return {
    analysis: investigation.log_analysis || {},
    classification: investigation.classification || {},
    rootCause: investigation.root_cause_analysis || {},
    memories: result?.historical_memories || [],
    summary: result?.historical_summary || {},
    comparison: result?.historical_comparison || {},
  };
}

function normalizePath(value) {
  return String(value || "")
    .replaceAll("\\", "/")
    .replace(/^\.\/+/, "")
    .toLowerCase();
}

function getNodeColor(type) {
  return {
    project: "#ffd479",
    directory: "#927cff",
    file: "#46e4cb",
    class: "#e18cff",
    function: "#ff9dba",
    async_function: "#ffbd80",
  }[type] || "#b6c8e8";
}

function getNodeTypeLabel(type) {
  return {
    project: "PROJECT ROOT",
    directory: "DIRECTORY",
    file: "SOURCE FILE",
    class: "PYTHON CLASS",
    function: "PYTHON FUNCTION",
    async_function: "ASYNC FUNCTION",
  }[type] || String(type || "NODE").toUpperCase();
}

function expandScanNodes(scan) {
  const original = scan?.nodes || [];
  const expanded = [...original];

  original
    .filter((node) => node.type === "file" && Array.isArray(node.symbols))
    .forEach((file) => {
      file.symbols.forEach((symbol, index) => {
        expanded.push({
          id: `${file.id}::${symbol.name}::${symbol.line ?? index}`,
          name: symbol.name,
          type: symbol.type || "function",
          path: file.path,
          parent_id: file.id,
          line: symbol.line,
          end_line: symbol.end_line,
          file_id: file.id,
        });
      });
    });

  return expanded;
}

// Connect scanner diagnostics to the relevant file nodes.
function buildErrorIndex(scan, nodes) {
  const errorMap = new Map();

  const fileNodes = nodes.filter((node) => node.type === "file");

  function addError(path, error) {
    const normalized = normalizePath(path);

    if (!normalized) return;

    const file = fileNodes.find(
      (node) => normalizePath(node.path) === normalized
    );

    if (!file) return;

    if (!errorMap.has(file.id)) {
      errorMap.set(file.id, []);
    }

    errorMap.get(file.id).push(error);
  }

  for (const file of fileNodes) {
    if (file.syntax_error) {
      addError(file.path, {
        severity: "critical",
        type: "SYNTAX_ERROR",
        line: file.syntax_error.line,
        message: file.syntax_error.message,
      });
    }
  }

  for (const diagnostic of scan?.diagnostics || []) {
    const path = diagnostic.file || diagnostic.path;

    if (!path) continue;

    const type = String(diagnostic.type || "").toUpperCase();

    const severity =
      type.includes("SYNTAX") || type.includes("ERROR")
        ? "critical"
        : "warning";

    addError(path, {
      severity,
      type: diagnostic.type || "SCANNER_FINDING",
      line: diagnostic.line,
      message: diagnostic.message || "Scanner finding",
    });
  }

  // Avoid duplicate entries from syntax_error and diagnostics.
  for (const [id, errors] of errorMap) {
    const unique = new Map();

    errors.forEach((error) => {
      const key = `${error.type}:${error.line}:${error.message}`;
      unique.set(key, error);
    });

    errorMap.set(id, [...unique.values()]);
  }

  return errorMap;
}

function getErrorState(node, errorIndex) {
  if (!node) return null;

  const fileId = node.type === "file"
    ? node.id
    : node.file_id || node.parent_id;

  const errors = errorIndex.get(fileId) || [];

  if (!errors.length) return null;

  return {
    errors,
    severity: errors.some((error) => error.severity === "critical")
      ? "critical"
      : "warning",
  };
}

function buildDependencyModel(scan, nodes) {
  const files = nodes.filter((node) => node.type === "file");

  const byPath = new Map(
    files.map((file) => [normalizePath(file.path), file])
  );

  const edges = [];
  const unresolved = [];

  for (const item of scan?.imports || []) {
    const sourcePath = normalizePath(
      item.source_file || item.file || ""
    );

    const source = byPath.get(sourcePath);
    const moduleName = String(item.module || item.name || "").trim();

    if (!source || !moduleName) {
      unresolved.push(item);
      continue;
    }

    const modulePath = normalizePath(
      moduleName.replaceAll(".", "/")
    );

    const candidates = [
      `${modulePath}.py`,
      `${modulePath}/__init__.py`,
    ];

    let target = files.find((file) => {
      const path = normalizePath(file.path);

      return candidates.some(
        (candidate) =>
          path === candidate || path.endsWith(`/${candidate}`)
      );
    });

    if (!target) {
      const lastPart = moduleName.split(".").pop();

      const matches = files.filter((file) => {
        const basename = normalizePath(file.path).split("/").pop();
        return basename === `${lastPart}.py`;
      });

      if (matches.length === 1) target = matches[0];
    }

    if (target && target.id !== source.id) {
      edges.push({
        id: `${source.id}->${target.id}:${item.line || 0}`,
        from: source.id,
        to: target.id,
        module: moduleName,
        line: item.line,
      });
    } else {
      unresolved.push(item);
    }
  }

  const uniqueEdges = [
    ...new Map(
      edges.map((edge) => [
        `${edge.from}->${edge.to}`,
        edge,
      ])
    ).values(),
  ];

  return { files, edges: uniqueEdges, unresolved };
}

function calculateImpact(selectedNode, dependencyModel) {
  if (!selectedNode) return null;

  const selectedFile = selectedNode.type === "file"
    ? selectedNode
    : dependencyModel.files.find(
        (file) =>
          file.id === selectedNode.file_id ||
          normalizePath(file.path) === normalizePath(selectedNode.path)
      );

  if (!selectedFile) return null;

  const reverseGraph = new Map();

  dependencyModel.edges.forEach((edge) => {
    if (!reverseGraph.has(edge.to)) {
      reverseGraph.set(edge.to, []);
    }

    reverseGraph.get(edge.to).push(edge.from);
  });

  const visited = new Set([selectedFile.id]);
  const queue = [selectedFile.id];

  while (queue.length) {
    const current = queue.shift();

    for (const dependent of reverseGraph.get(current) || []) {
      if (!visited.has(dependent)) {
        visited.add(dependent);
        queue.push(dependent);
      }
    }
  }

  const affectedIds = [...visited].filter(
    (id) => id !== selectedFile.id
  );

  const affectedFiles = dependencyModel.files.filter(
    (file) => affectedIds.includes(file.id)
  );

  const denominator = Math.max(dependencyModel.files.length - 1, 1);

  return {
    selectedFile,
    affectedFiles,
    score: Math.round(
      (affectedFiles.length / denominator) * 100
    ),
    directCount: (reverseGraph.get(selectedFile.id) || []).length,
    totalFiles: dependencyModel.files.length,
  };
}

// 3D constellation layout.
function makeGraphLayout(nodes, dependencyEdges = []) {
  const visible = nodes
    .filter((node) => node.type !== "project")
    .slice(0, 180);

  if (!visible.length) {
    return {
      nodes: [],
      edges: [],
      dependencyEdges: [],
      truncated: false,
    };
  }

  const indexById = new Map(
    visible.map((node, index) => [node.id, index])
  );

  const positions = [];
  const velocities = [];
  const structuralLinks = [];
  const importLinks = [];

  function hashString(value) {
    let hash = 2166136261;

    for (let i = 0; i < value.length; i++) {
      hash ^= value.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }

    return hash >>> 0;
  }

  function random(seed) {
    let value = seed;

    return () => {
      value = (value * 1664525 + 1013904223) >>> 0;
      return value / 4294967296;
    };
  }

  visible.forEach((node) => {
    const rand = random(hashString(node.id));
    const theta = rand() * Math.PI * 2;
    const phi = Math.acos(2 * rand() - 1);
    const radius = 7 + rand() * 9;

    positions.push([
      radius * Math.sin(phi) * Math.cos(theta),
      radius * Math.sin(phi) * Math.sin(theta),
      radius * Math.cos(phi),
    ]);

    velocities.push([0, 0, 0]);
  });

  visible.forEach((node) => {
    if (!node.parent_id) return;

    const parentIndex = indexById.get(node.parent_id);
    const childIndex = indexById.get(node.id);

    if (parentIndex === undefined || childIndex === undefined) return;

    structuralLinks.push({
      from: parentIndex,
      to: childIndex,
      fromId: visible[parentIndex].id,
      toId: node.id,
      distance: ["class", "function", "async_function"].includes(node.type)
        ? 2.1
        : 4.2,
      strength: 0.035,
    });
  });

  dependencyEdges.forEach((edge) => {
    const from = indexById.get(edge.from);
    const to = indexById.get(edge.to);

    if (from === undefined || to === undefined) return;

    importLinks.push({
      ...edge,
      from,
      to,
      fromId: edge.from,
      toId: edge.to,
      distance: 4.5,
      strength: 0.065,
    });
  });

  const allLinks = [...structuralLinks, ...importLinks];

  for (let iteration = 0; iteration < 190; iteration++) {
    const forces = visible.map(() => [0, 0, 0]);

    for (let i = 0; i < positions.length; i++) {
      for (let j = i + 1; j < positions.length; j++) {
        const dx = positions[i][0] - positions[j][0];
        const dy = positions[i][1] - positions[j][1];
        const dz = positions[i][2] - positions[j][2];

        const distanceSq = dx * dx + dy * dy + dz * dz + 0.15;
        const distance = Math.sqrt(distanceSq);
        const force = 5.5 / (distanceSq * distance);

        for (let axis = 0; axis < 3; axis++) {
          const delta = [dx, dy, dz][axis] * force;
          forces[i][axis] += delta;
          forces[j][axis] -= delta;
        }
      }
    }

    allLinks.forEach((link) => {
      const a = positions[link.from];
      const b = positions[link.to];

      const dx = b[0] - a[0];
      const dy = b[1] - a[1];
      const dz = b[2] - a[2];

      const distance = Math.sqrt(dx * dx + dy * dy + dz * dz) + 0.001;
      const force = (distance - link.distance) * link.strength;

      const vector = [
        (dx / distance) * force,
        (dy / distance) * force,
        (dz / distance) * force,
      ];

      for (let axis = 0; axis < 3; axis++) {
        forces[link.from][axis] += vector[axis];
        forces[link.to][axis] -= vector[axis];
      }
    });

    positions.forEach((position, index) => {
      for (let axis = 0; axis < 3; axis++) {
        forces[index][axis] -= position[axis] * 0.0015;

        velocities[index][axis] =
          (velocities[index][axis] + forces[index][axis]) * 0.78;

        position[axis] += velocities[index][axis] * 0.12;
      }
    });
  }

  const graphNodes = visible.map((node, index) => ({
    ...node,
    position: positions[index],
  }));

  return {
    nodes: graphNodes,

    edges: structuralLinks.map((link) => ({
      id: `${link.fromId}->${link.toId}`,
      fromId: link.fromId,
      toId: link.toId,
      from: positions[link.from],
      to: positions[link.to],
    })),

    dependencyEdges: importLinks.map((link) => ({
      ...link,
      fromPosition: positions[link.from],
      toPosition: positions[link.to],
    })),

    truncated: nodes.length > 180,
  };
}

function GraphNode({
  node,
  selected,
  dimmed,
  errorState,
  onSelect,
}) {
  const [hovered, setHovered] = useState(false);

  const isError = errorState?.severity === "critical";
  const isWarning = errorState?.severity === "warning";

  const baseColor = getNodeColor(node.type);

  const color = isError
    ? "#ff263f"
    : isWarning
      ? "#ffad32"
      : baseColor;

  const radius =
    node.type === "directory" ? 0.19 :
    node.type === "file" ? 0.14 :
    node.type === "class" ? 0.115 :
    0.095;

  const opacity = dimmed ? 0.10 : 1;

  return (
    <group position={node.position}>
      {/* Outer warning beacon */}
      {(isError || isWarning) && (
        <mesh scale={isError ? 5.5 : 4}>
          <sphereGeometry args={[radius, 24, 24]} />
          <meshBasicMaterial
            color={color}
            transparent
            opacity={dimmed ? 0.015 : isError ? 0.13 : 0.09}
            depthWrite={false}
          />
        </mesh>
      )}

      {/* Main node */}
      <mesh
        onClick={(event) => {
          event.stopPropagation();
          onSelect(node.id);
        }}
        onPointerOver={() => {
          document.body.style.cursor = "pointer";
          setHovered(true);
        }}
        onPointerOut={() => {
          document.body.style.cursor = "auto";
          setHovered(false);
        }}
      >
        <sphereGeometry args={[radius, 24, 24]} />

        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={
            dimmed ? 0.1 :
            isError ? 4.5 :
            isWarning ? 2.8 :
            selected ? 2.8 :
            hovered ? 2 : 0.85
          }
          transparent
          opacity={opacity}
          roughness={0.25}
          metalness={0.2}
        />
      </mesh>

      {/* Error pulse ring */}
      {(isError || isWarning) && !dimmed && (
        <mesh scale={isError ? 2.8 : 2.2}>
          <sphereGeometry args={[radius, 20, 20]} />
          <meshBasicMaterial
            color={color}
            wireframe
            transparent
            opacity={isError ? 0.55 : 0.3}
          />
        </mesh>
      )}

      {/* Soft star glow */}
      <mesh scale={selected ? 4 : isError ? 3.8 : 2.4}>
        <sphereGeometry args={[radius, 20, 20]} />
        <meshBasicMaterial
          color={color}
          transparent
          opacity={
            dimmed ? 0.01 :
            isError ? 0.32 :
            isWarning ? 0.20 :
            selected ? 0.2 : 0.055
          }
          depthWrite={false}
        />
      </mesh>

      {(selected || hovered) && (
        <Html
          position={[0, 0.4, 0]}
          center
          distanceFactor={12}
          style={{ pointerEvents: "none" }}
        >
          <div
            className="node-label code-node-label selected"
            style={{
              borderColor: color,
              boxShadow: `0 0 18px ${color}66`,
            }}
          >
            <span className="node-label-name">
              {isError ? "⚠ " : isWarning ? "● " : ""}
              {node.name}
            </span>
            <span className="node-label-status">
              {isError ? "CRITICAL ERROR" :
                isWarning ? "WARNING" : node.type}
              {node.line ? ` · L${node.line}` : ""}
            </span>
          </div>
        </Html>
      )}
    </group>
  );
}

function CodebaseScene({
  nodes,
  dependencyEdges,
  errorIndex,
  selectedId,
  onSelect,
}) {
  const graph = useMemo(
    () => makeGraphLayout(nodes, dependencyEdges),
    [nodes, dependencyEdges]
  );

  const relatedIds = useMemo(() => {
    const related = new Set();

    if (!selectedId) return related;

    related.add(selectedId);

    [...graph.edges, ...graph.dependencyEdges].forEach((edge) => {
      if (edge.fromId === selectedId) related.add(edge.toId);
      if (edge.toId === selectedId) related.add(edge.fromId);
    });

    return related;
  }, [graph, selectedId]);

  const errorLinkIds = useMemo(() => {
    const ids = new Set();

    graph.dependencyEdges.forEach((edge) => {
      if (errorIndex.has(edge.fromId) || errorIndex.has(edge.toId)) {
        ids.add(edge.id);
      }
    });

    graph.edges.forEach((edge) => {
      if (errorIndex.has(edge.fromId) || errorIndex.has(edge.toId)) {
        ids.add(edge.id);
      }
    });

    return ids;
  }, [graph, errorIndex]);

  if (!graph.nodes.length) {
    return (
      <div className="code-empty-scene">
        <Network size={34} />
        <strong>No codebase graph yet</strong>
        <span>Enter a project path and scan your codebase.</span>
      </div>
    );
  }

  return (
    <Canvas
      camera={{ position: [0, 0, 25], fov: 48 }}
      dpr={[1, 1.5]}
      gl={{ alpha: true, antialias: true }}
    >
      <ambientLight intensity={1.2} />
      <pointLight position={[5, 6, 8]} intensity={2.2} color="#bd73ff" />
      <pointLight position={[-7, -4, 4]} intensity={1.8} color="#38e5d0" />

      <Stars
        radius={65}
        depth={55}
        count={1300}
        factor={2}
        fade
        speed={0.25}
      />

      {/* Structural relationships */}
      {graph.edges.map((edge) => {
        const errorLink = errorLinkIds.has(edge.id);

        const highlighted =
          !selectedId ||
          (relatedIds.has(edge.fromId) && relatedIds.has(edge.toId));

        return (
          <Line
            key={edge.id}
            points={[edge.from, edge.to]}
            color={errorLink ? "#ff304f" : "#9278e8"}
            lineWidth={errorLink ? 2.5 : 1}
            transparent
            opacity={
              errorLink ? (highlighted ? 1 : 0.25)
                : highlighted ? 0.48 : 0.045
            }
          />
        );
      })}

      {/* Import relationships */}
      {graph.dependencyEdges.map((edge) => {
        const errorLink = errorLinkIds.has(edge.id);

        const highlighted =
          !selectedId ||
          (relatedIds.has(edge.fromId) && relatedIds.has(edge.toId));

        return (
          <Line
            key={`dependency-${edge.id}`}
            points={[edge.fromPosition, edge.toPosition]}
            color={errorLink ? "#ff263f" : "#ff75d8"}
            lineWidth={errorLink ? 2.8 : 1.8}
            transparent
            opacity={
              errorLink ? (highlighted ? 1 : 0.28)
                : highlighted ? 0.9 : 0.045
            }
          />
        );
      })}

      {graph.nodes.map((node) => (
        <GraphNode
          key={node.id}
          node={node}
          selected={selectedId === node.id}
          dimmed={Boolean(selectedId) && !relatedIds.has(node.id)}
          errorState={getErrorState(node, errorIndex)}
          onSelect={onSelect}
        />
      ))}

      <OrbitControls
        enablePan
        enableZoom
        minDistance={7}
        maxDistance={55}
        enableDamping
        dampingFactor={0.06}
      />
    </Canvas>
  );
}

function CodebaseExplorer() {
  const [projectPath, setProjectPath] = useState(DEFAULT_PROJECT_PATH);
  const [scan, setScan] = useState(null);
  const [selectedId, setSelectedId] = useState("");
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState("");
  const [filter, setFilter] = useState("all");
  const [searchTerm, setSearchTerm] = useState("");

  const runScan = async () => {
    if (!projectPath.trim()) {
      setScanError("Enter the full project folder path.");
      return;
    }

    setScanning(true);
    setScanError("");

    try {
      const response = await fetch(`${API}/codebase/scan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_path: projectPath.trim() }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Codebase scan failed.");
      }

      setScan(data);
      setSelectedId(data.nodes?.find((node) => node.type === "file")?.id || "");
    } catch (error) {
      setScanError(error.message || "Could not connect to the scanner.");
    } finally {
      setScanning(false);
    }
  };

  const nodes = useMemo(() => expandScanNodes(scan), [scan]);
  const summary = scan?.summary || {};
  const diagnostics = scan?.diagnostics || [];

  const dependencyModel = useMemo(
    () => buildDependencyModel(scan, nodes),
    [scan, nodes]
  );

  const errorIndex = useMemo(
    () => buildErrorIndex(scan, nodes),
    [scan, nodes]
  );

  const criticalCount = [...errorIndex.values()]
    .flat()
    .filter((error) => error.severity === "critical").length;

  const warningCount = [...errorIndex.values()]
    .flat()
    .filter((error) => error.severity === "warning").length;

  const errorFileCount = errorIndex.size;

  const selectedNode = nodes.find((node) => node.id === selectedId);

  const selectedError = getErrorState(selectedNode, errorIndex);

  const impact = useMemo(
    () => calculateImpact(selectedNode, dependencyModel),
    [selectedNode, dependencyModel]
  );

  const filteredNodes = useMemo(() => {
    const query = searchTerm.trim().toLowerCase();

    return nodes.filter((node) => {
      const typeMatches =
        filter === "all" ||
        (filter === "folders" && node.type === "directory") ||
        (filter === "files" && node.type === "file") ||
        (filter === "symbols" &&
          ["class", "function", "async_function"].includes(node.type)) ||
        (filter === "errors" && Boolean(getErrorState(node, errorIndex)));

      const searchMatches =
        !query ||
        node.name?.toLowerCase().includes(query) ||
        node.path?.toLowerCase().includes(query);

      return typeMatches && searchMatches;
    });
  }, [nodes, filter, searchTerm, errorIndex]);

  return (
    <div className="code-explorer">
      <section className="panel scan-control-panel">
        <div className="panel-header">
          <div>
            <div className="panel-kicker">CODEBASE INTELLIGENCE / SCANNER</div>
            <h2>Repository discovery</h2>
            <p>Read-only structural analysis of your selected project.</p>
          </div>
          <div className="analysis-icon"><ScanSearch size={20} /></div>
        </div>

        <label className="field-label" htmlFor="project-path">
          PROJECT DIRECTORY
        </label>

        <div className="scan-input-row">
          <input
            id="project-path"
            className="project-path-input"
            value={projectPath}
            onChange={(event) => setProjectPath(event.target.value)}
            placeholder="C:\path\to\your\project"
            spellCheck="false"
          />

          <button
            className="primary-button scan-button"
            onClick={runScan}
            disabled={scanning}
          >
            {scanning
              ? <><RefreshCw className="spin" size={16} /> Scanning...</>
              : <><ScanSearch size={16} /> Scan project</>}
          </button>
        </div>

        {scanError && (
          <div className="error-message">
            <AlertTriangle size={15} />{scanError}
          </div>
        )}

        <div className="scan-safety-note">
          <ShieldCheck size={14} />
          Read-only scan · Excludes environment secrets and generated folders
        </div>
      </section>

      <section className="code-metrics-grid">
        <MetricCard
          icon={Folder}
          label="Directories"
          value={summary.total_directories ?? "—"}
          detail="Discovered folders"
        />
        <MetricCard
          icon={FileCode2}
          label="Files scanned"
          value={summary.total_files ?? "—"}
          detail="Supported text files"
        />
        <MetricCard
          icon={Code2}
          label="Code symbols"
          value={summary.total_symbols ?? "—"}
          detail="Classes and functions"
        />
        <MetricCard
          icon={AlertTriangle}
          label="Syntax errors"
          value={summary.syntax_errors ?? "—"}
          detail="Python parser findings"
          status={summary.syntax_errors > 0 ? "bad" : undefined}
        />
      </section>

      {/* Error Beacon dashboard */}
      <section className="panel error-beacon-panel">
        <div className="panel-header">
          <div>
            <div className="panel-kicker">LIVE CODE HEALTH SIGNAL</div>
            <h2>Error Beacon System</h2>
            <p>Detected scanner findings highlighted in the 3D repository universe.</p>
          </div>
          <div className="analysis-icon">
            <Zap size={20} />
          </div>
        </div>

        <div className="error-beacon-grid">
          <div className="error-beacon-card critical">
            <span>CRITICAL FINDINGS</span>
            <strong>{criticalCount}</strong>
            <small>Syntax and error-level diagnostics</small>
          </div>

          <div className="error-beacon-card warning">
            <span>WARNINGS</span>
            <strong>{warningCount}</strong>
            <small>Non-critical scanner findings</small>
          </div>

          <div className="error-beacon-card affected">
            <span>AFFECTED FILES</span>
            <strong>{errorFileCount}</strong>
            <small>Files with mapped findings</small>
          </div>
        </div>
      </section>

      <section className="panel code-map-panel">
        <div className="panel-header">
          <div>
            <div className="panel-kicker">INTERACTIVE REPOSITORY GRAPH</div>
            <h2>3D Code Universe</h2>
            <p>Red = errors · Amber = warnings · Pink = imports · Violet = structure.</p>
          </div>
          <div className="map-count">
            {nodes.length ? `${nodes.length} graph nodes` : "Awaiting scan"}
          </div>
        </div>

        <div className="code-legend">
          {[
            ["#ff263f", "Critical error"],
            ["#ffad32", "Warning"],
            ["#9278e8", "Structure"],
            ["#46e4cb", "Healthy file"],
            ["#ff75d8", "Import link"],
          ].map(([color, label]) => (
            <span className="legend-item" key={label}>
              <i
                style={{
                  background: color,
                  boxShadow: `0 0 12px ${color}`,
                }}
              />
              {label}
            </span>
          ))}
        </div>

        <div className="scene-container code-scene-container">
          <CodebaseScene
            nodes={nodes}
            dependencyEdges={dependencyModel.edges}
            errorIndex={errorIndex}
            selectedId={selectedId}
            onSelect={setSelectedId}
          />

          <div className="scene-hint">
            <span className="hint-dot" />
            SELECT NODE · DRAG TO ROTATE · SCROLL TO ZOOM
          </div>
        </div>

        <div className="graph-notice">
          {dependencyModel.edges.length} resolved import relationships ·
          {" "}{dependencyModel.unresolved.length} unresolved imports ·
          {" "}{errorFileCount} files with findings.
          {nodes.length > 180
            ? " The graph is limited to 180 nodes."
            : ""}
        </div>
      </section>

      <section className="panel dependency-panel">
        <div className="panel-header">
          <div>
            <div className="panel-kicker">DEPENDENCY INTELLIGENCE</div>
            <h2>Change impact analysis</h2>
            <p>Select a file to estimate its dependent files.</p>
          </div>
          <div className="analysis-icon"><Workflow size={20} /></div>
        </div>

        {impact ? (
          <div className="impact-layout">
            <div className="impact-score-card">
              <span>DEPENDENCY EXPOSURE INDEX</span>
              <strong>{impact.score}<small>/100</small></strong>
              <div className="impact-meter">
                <i style={{ width: `${impact.score}%` }} />
              </div>
              <p>
                Share of scanned files transitively dependent on this file.
                This is not a failure probability.
              </p>
            </div>

            <div className="impact-details">
              <div className="impact-stat">
                <span>SELECTED FILE</span>
                <strong>{impact.selectedFile.name}</strong>
                <small>{impact.selectedFile.path}</small>
              </div>

              <div className="impact-counts">
                <div>
                  <span>Direct dependents</span>
                  <strong>{impact.directCount}</strong>
                </div>
                <div>
                  <span>Total affected files</span>
                  <strong>{impact.affectedFiles.length}</strong>
                </div>
                <div>
                  <span>Scanned Python files</span>
                  <strong>{impact.totalFiles}</strong>
                </div>
              </div>

              <div className="affected-list">
                <span className="impact-list-title">AFFECTED FILES</span>
                {impact.affectedFiles.length
                  ? impact.affectedFiles.slice(0, 12).map((file) => (
                      <button
                        key={file.id}
                        onClick={() => setSelectedId(file.id)}
                      >
                        <FileCode2 size={14} />
                        <span>{file.path}</span>
                        <ChevronRight size={13} />
                      </button>
                    ))
                  : <p>No dependent files were resolved.</p>}
              </div>
            </div>
          </div>
        ) : (
          <div className="empty-inspector">
            Select a file to calculate dependency impact.
          </div>
        )}

        {dependencyModel.unresolved.length > 0 && (
          <div className="unresolved-note">
            <AlertTriangle size={14} />
            {dependencyModel.unresolved.length} imports could not be matched.
            External packages and ambiguous names are excluded.
          </div>
        )}
      </section>

      <section className="code-detail-grid">
        <div className="panel node-inspector-panel">
          <div className="panel-header">
            <div>
              <div className="panel-kicker">SELECTED OBJECT</div>
              <h2>Node inspector</h2>
              <p>Metadata from the selected code element.</p>
            </div>
            <Code2 size={20} className="muted-icon" />
          </div>

          {selectedNode ? (
            <div className="selected-node-details">
              <span className="node-type-chip">
                {getNodeTypeLabel(selectedNode.type)}
              </span>

              <h3>{selectedNode.name}</h3>
              <p className="node-path">{selectedNode.path || "."}</p>

              {selectedError && (
                <div
                  className="diagnostic-card"
                  style={{
                    borderColor: selectedError.severity === "critical"
                      ? "#ff263f"
                      : "#ffad32",
                    boxShadow: `0 0 18px ${
                      selectedError.severity === "critical"
                        ? "#ff263f44"
                        : "#ffad3244"
                    }`,
                  }}
                >
                  <AlertTriangle size={17} />
                  <div>
                    <strong>
                      {selectedError.severity === "critical"
                        ? "Critical error detected"
                        : "Warning detected"}
                    </strong>

                    {selectedError.errors.map((error, index) => (
                      <p key={index}>
                        {error.type}
                        {error.line ? ` · Line ${error.line}` : ""}
                        {error.message ? ` · ${error.message}` : ""}
                      </p>
                    ))}
                  </div>
                </div>
              )}

              <div className="detail-grid">
                <div>
                  <span>Parent</span>
                  <strong>{selectedNode.parent_id || "None"}</strong>
                </div>
                <div>
                  <span>Line</span>
                  <strong>{selectedNode.line ?? "—"}</strong>
                </div>
                <div>
                  <span>End line</span>
                  <strong>{selectedNode.end_line ?? "—"}</strong>
                </div>
                <div>
                  <span>File size</span>
                  <strong>
                    {selectedNode.size_bytes != null
                      ? `${selectedNode.size_bytes.toLocaleString()} bytes`
                      : "—"}
                  </strong>
                </div>
              </div>

              {selectedNode.sha256 && (
                <div className="hash-block">
                  <span>SHA256 CHECKSUM</span>
                  <code>{selectedNode.sha256}</code>
                </div>
              )}

              {selectedNode.symbols?.length > 0 && (
                <div className="symbol-summary">
                  <span>SYMBOLS IN THIS FILE</span>
                  <strong>{selectedNode.symbols.length}</strong>
                </div>
              )}

              {selectedNode.imports?.length > 0 && (
                <div className="symbol-summary">
                  <span>IMPORTS IN THIS FILE</span>
                  <strong>{selectedNode.imports.length}</strong>
                </div>
              )}
            </div>
          ) : (
            <div className="empty-inspector">
              Select a node in the graph or browser.
            </div>
          )}
        </div>

        <div className="panel node-browser-panel">
          <div className="panel-header">
            <div>
              <div className="panel-kicker">REPOSITORY INDEX</div>
              <h2>Node browser</h2>
              <p>Search and select discovered elements.</p>
            </div>
            <Layers3 size={20} className="muted-icon" />
          </div>

          <div className="node-search-row">
            <Search size={16} />
            <input
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              placeholder="Search files, folders, symbols..."
            />
            {searchTerm && (
              <button onClick={() => setSearchTerm("")}>
                <X size={15} />
              </button>
            )}
          </div>

          <div className="node-filter-row">
            {[
              ["all", "All"],
              ["folders", "Folders"],
              ["files", "Files"],
              ["symbols", "Symbols"],
              ["errors", "Errors"],
            ].map(([value, label]) => (
              <button
                key={value}
                className={filter === value ? "active" : ""}
                onClick={() => setFilter(value)}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="node-browser-list">
            {filteredNodes.slice(0, 250).map((node) => {
              const error = getErrorState(node, errorIndex);

              return (
                <button
                  key={node.id}
                  className={`node-browser-item ${
                    selectedId === node.id ? "active" : ""
                  }`}
                  onClick={() => setSelectedId(node.id)}
                >
                  <span
                    className="browser-node-dot"
                    style={{
                      background: error
                        ? error.severity === "critical"
                          ? "#ff263f"
                          : "#ffad32"
                        : getNodeColor(node.type),
                      boxShadow: error
                        ? `0 0 12px ${
                            error.severity === "critical"
                              ? "#ff263f"
                              : "#ffad32"
                          }`
                        : "none",
                    }}
                  />

                  <span className="browser-node-text">
                    <strong>{node.name}</strong>
                    <small>{node.path || "."}</small>
                  </span>

                  <span className="browser-node-type">
                    {error ? "ERROR" : node.type}
                  </span>
                </button>
              );
            })}

            {!filteredNodes.length && (
              <div className="empty-inspector">
                No matching nodes found.
              </div>
            )}
          </div>

          {filteredNodes.length > 250 && (
            <div className="graph-notice">
              Showing first 250 matches. Refine your search.
            </div>
          )}
        </div>
      </section>

      <section className="panel diagnostics-panel">
        <div className="panel-header">
          <div>
            <div className="panel-kicker">STATIC ANALYSIS FINDINGS</div>
            <h2>Diagnostics</h2>
            <p>Scanner findings with file and line references.</p>
          </div>
          <div className="diagnostic-count">
            {diagnostics.length} findings
          </div>
        </div>

        {diagnostics.length ? (
          <div className="diagnostic-list">
            {diagnostics.slice(0, 100).map((item, index) => (
              <div
                className="diagnostic-row"
                key={`${item.file || item.path || item.type}-${index}`}
              >
                <AlertTriangle size={15} />
                <div>
                  <strong>{item.type?.replaceAll("_", " ")}</strong>
                  <p>
                    {item.file || item.path || "Project"}
                    {item.line ? ` · Line ${item.line}` : ""}
                    {item.message ? ` · ${item.message}` : ""}
                  </p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-diagnostics">
            <CheckCircle2 size={19} />
            {scan
              ? "No scanner diagnostics were reported."
              : "Run a scan to inspect project diagnostics."}
          </div>
        )}
      </section>
    </div>
  );
}

function App() {
  const [backend, setBackend] = useState("CHECKING");
  const [logs, setLogs] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState(null);
  const [activeTab, setActiveTab] = useState("overview");

  const refreshHealth = useCallback(async () => {
    try {
      const response = await fetch(`${API}/health`);

      if (!response.ok) throw new Error("Backend unavailable");

      await response.json();
      setBackend("ONLINE");
    } catch {
      setBackend("OFFLINE");
    }
  }, []);

  useEffect(() => {
    refreshHealth();

    const interval = setInterval(refreshHealth, 15000);

    return () => clearInterval(interval);
  }, [refreshHealth]);

  const investigate = async () => {
    const lines = logs
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean);

    if (!lines.length) {
      setError("Paste application logs before starting an investigation.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API}/investigate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ logs: lines }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Investigation failed.");
      }

      setResult(data);
      setLastUpdated(new Date());
      setActiveTab("investigation");
    } catch (err) {
      setError(err.message || "Could not connect to the investigation service.");
    } finally {
      setLoading(false);
    }
  };

  const data = getInvestigationData(result);

  const category =
    data.classification.category ||
    data.classification.predicted_category ||
    "Awaiting investigation";

  const rootCause =
    data.rootCause.possible_cause ||
    data.rootCause.root_cause ||
    data.rootCause.explanation ||
    data.rootCause.description ||
    "Submit logs to generate a root-cause analysis.";

  const incidentCount =
    data.analysis.total_errors ??
    data.analysis.error_count ??
    data.analysis.errors?.length ??
    "—";

  const memoryCount = Array.isArray(data.memories)
    ? data.memories.length
    : "—";

  const pageTitle = {
    overview: "System Overview",
    investigation: "Incident Investigation",
    memory: "Organizational Memory",
    code: "Codebase Intelligence",
  }[activeTab];

  return (
    <div className="app-shell">
      <CosmicBackground />

      <aside className="sidebar">
        <div className="brand">
          <div className="brand-symbol">
            <ShieldCheck size={23} />
          </div>
          <div>
            <div className="brand-name">SENTINELOPS</div>
            <div className="brand-subtitle">INTELLIGENCE PLATFORM</div>
          </div>
        </div>

        <div className="sidebar-section">WORKSPACE</div>

        <nav className="nav-list">
          <button
            className={`nav-item ${activeTab === "overview" ? "active" : ""}`}
            onClick={() => setActiveTab("overview")}
          >
            <Activity size={18} /> Overview
          </button>

          <button
            className={`nav-item ${activeTab === "code" ? "active" : ""}`}
            onClick={() => setActiveTab("code")}
          >
            <Code2 size={18} /> Code Explorer
          </button>

          <button
            className={`nav-item ${activeTab === "investigation" ? "active" : ""}`}
            onClick={() => setActiveTab("investigation")}
          >
            <Search size={18} /> Investigation
          </button>

          <button
            className={`nav-item ${activeTab === "memory" ? "active" : ""}`}
            onClick={() => setActiveTab("memory")}
          >
            <BrainCircuit size={18} /> Memory Explorer
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="environment-card">
            <div className="environment-top">
              <span className="environment-dot" /> DEVELOPMENT
            </div>
            <div className="environment-name">SentinelOps AI</div>
            <div className="environment-caption">Operations workspace</div>
          </div>

          <div className="sidebar-version">
            SENTINELOPS · V1.3 ERROR BEACONS
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            <span>OPERATIONS CENTER</span>
            <ChevronRight size={14} />
            <strong>{pageTitle}</strong>
          </div>

          <div className="topbar-right">
            <div className={`connection-pill ${backend.toLowerCase()}`}>
              <span />BACKEND {backend}
            </div>
            <div className="profile-avatar">SO</div>
          </div>
        </header>

        <div className="page-content">
          <section className="page-heading">
            <div>
              <div className="eyebrow">
                <Sparkles size={13} /> COSMIC INTELLIGENCE SYSTEM
              </div>
              <h1>{pageTitle}</h1>
              <p>
                {activeTab === "code"
                  ? "Explore code, dependencies, errors and change impact."
                  : "Observe infrastructure, investigate failures and understand system connections."}
              </p>
            </div>

            <button className="refresh-button" onClick={refreshHealth}>
              <RefreshCw size={16} /> Refresh status
            </button>
          </section>

          {activeTab === "code" ? (
            <CodebaseExplorer />
          ) : (
            <>
              <section className="metrics-grid">
                <MetricCard
                  icon={Server}
                  label="Backend"
                  value={backend === "ONLINE" ? "Online" : backend}
                  detail="FastAPI service"
                  status={backend === "ONLINE" ? "good" : "bad"}
                />

                <MetricCard
                  icon={AlertTriangle}
                  label="Detected errors"
                  value={incidentCount}
                  detail="From latest analysis"
                />

                <MetricCard
                  icon={BrainCircuit}
                  label="Historical memories"
                  value={memoryCount}
                  detail="Retrieved from Hindsight"
                />

                <MetricCard
                  icon={Activity}
                  label="Classification"
                  value={category}
                  detail="Latest investigation"
                />
              </section>

              {activeTab === "memory" ? (
                <section className="panel memory-placeholder">
                  <BrainCircuit size={30} />
                  <h2>Organizational Memory</h2>
                  <p>
                    Hindsight memory retrieval is available through the existing
                    backend. The dedicated memory browser will be connected in
                    the next interface milestone.
                  </p>
                  <div className="memory-count">
                    {memoryCount} memories retrieved in the latest investigation
                  </div>
                </section>
              ) : (
                <>
                  <section className="panel investigation-panel">
                    <div className="panel-header">
                      <div>
                        <div className="panel-kicker">AI INVESTIGATION</div>
                        <h2>Analyze application logs</h2>
                        <p>Submit logs to trace errors and possible causes.</p>
                      </div>
                      <div className="terminal-icon">
                        <Terminal size={19} />
                      </div>
                    </div>

                    <textarea
                      className="log-input"
                      value={logs}
                      onChange={(event) => setLogs(event.target.value)}
                      placeholder={`2026-12-17 14:02:00 ERROR Database connection timeout\n2026-12-17 14:02:05 ERROR Application request failed\n2026-12-17 14:02:10 WARNING Connection pool unavailable`}
                      spellCheck="false"
                    />

                    {error && (
                      <div className="error-message">
                        <AlertTriangle size={15} /> {error}
                      </div>
                    )}

                    <div className="form-footer">
                      <span>
                        {logs.split("\n").filter((line) => line.trim()).length}
                        {" "}log lines
                      </span>

                      <button
                        className="primary-button"
                        onClick={investigate}
                        disabled={loading || backend !== "ONLINE"}
                      >
                        {loading
                          ? <><RefreshCw className="spin" size={16} /> Investigating...</>
                          : <>Run investigation <ArrowUpRight size={16} /></>}
                      </button>
                    </div>
                  </section>

                  <section className="panel root-cause-panel">
                    <div className="panel-header">
                      <div>
                        <div className="panel-kicker">INVESTIGATION OUTPUT</div>
                        <h2>Root-cause analysis</h2>
                        <p>Evidence-led explanation from the backend.</p>
                      </div>
                      <div className="analysis-icon">
                        <BrainCircuit size={20} />
                      </div>
                    </div>

                    <div className="cause-content">
                      <div className="cause-label">
                        <span className="cause-indicator" /> POSSIBLE CAUSE
                      </div>
                      <p>{rootCause}</p>
                    </div>

                    <div className="cause-footer">
                      <div>
                        <span>Category</span>
                        <strong>{category}</strong>
                      </div>
                      <div>
                        <span>Confidence</span>
                        <strong>
                          {data.rootCause.confidence ||
                            data.classification.confidence ||
                            "Not available"}
                        </strong>
                      </div>
                    </div>
                  </section>

                  <section className="panel timeline-panel">
                    <div className="panel-header">
                      <div>
                        <div className="panel-kicker">EVENT SEQUENCE</div>
                        <h2>Incident timeline</h2>
                        <p>Events extracted from submitted logs.</p>
                      </div>
                      <Clock3 size={19} className="muted-icon" />
                    </div>

                    <div className="timeline-list">
                      {logs.trim()
                        ? logs.split("\n")
                            .filter((line) => line.trim())
                            .map((line, index, list) => (
                              <div
                                className="timeline-event"
                                key={`${index}-${line}`}
                              >
                                <div className="timeline-marker">
                                  <span
                                    className={
                                      /\b(error|critical|failed|failure|timeout)\b/i.test(line)
                                        ? "marker-red"
                                        : /\bwarning\b/i.test(line)
                                          ? "marker-yellow"
                                          : "marker-blue"
                                    }
                                  />
                                  {index !== list.length - 1 && <i />}
                                </div>

                                <div className="timeline-text">
                                  <span>
                                    EVENT {String(index + 1).padStart(2, "0")}
                                  </span>
                                  <p>{line}</p>
                                </div>
                              </div>
                            ))
                        : (
                          <div className="empty-timeline">
                            <GitBranch size={23} />
                            <span>
                              Submit logs to populate the incident timeline.
                            </span>
                          </div>
                        )}
                    </div>
                  </section>
                </>
              )}
            </>
          )}

          <footer className="page-footer">
            <span>SENTINELOPS AI · COSMIC INTELLIGENCE PLATFORM</span>
            <span>
              {lastUpdated
                ? `LAST INVESTIGATION: ${lastUpdated.toLocaleTimeString()}`
                : "WAITING FOR FIRST INVESTIGATION"}
            </span>
          </footer>
        </div>
      </main>
    </div>
  );
}

function MetricCard({ icon: Icon, label, value, detail, status }) {
  return (
    <div className="metric-card">
      <div className="metric-top">
        <span>{label}</span>
        <Icon size={18} />
      </div>

      <div className="metric-value">{value}</div>

      <div className="metric-bottom">
        {status === "good"
          ? <CheckCircle2 size={13} className="green-icon" />
          : status === "bad"
            ? <AlertTriangle size={13} className="red-icon" />
            : <ArrowDown size={13} />}
        {detail}
      </div>
    </div>
  );
}

export default App;
