
import { useEffect, useState } from "react";
import "./App.css";

const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8080";

async function fetchJSON(path) {
  const response = await fetch(`${API}${path}`);
  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }
  return response.json();
}

function StatCard({ label, value, detail }) {
  return (
    <article className="stat-card">
      <p className="muted">{label}</p>
      <h2>{value}</h2>
      <p className="stat-detail">{detail}</p>
    </article>
  );
}

export default function App() {
  const [cluster, setCluster] = useState(null);
  const [overview, setOverview] = useState(null);
  const [pods, setPods] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [lastUpdated, setLastUpdated] = useState(null);

  async function refresh() {
    try {
      const [clusterData, overviewData, podData] = await Promise.all([
        fetchJSON("/api/cluster"),
        fetchJSON("/api/overview"),
        fetchJSON("/api/pods"),
      ]);

      setCluster(clusterData);
      setOverview(overviewData);
      setPods(podData);
      setError("");
      setLastUpdated(new Date());
    } catch (err) {
      setError(
        `${err.message}. Check that the local Dashboard API is running on port 8080.`
      );
    } finally {
      setLoading(false);
    }
  }

useEffect(() => {
  let cancelled = false;
  let timer;

  async function poll() {
    await refresh();

    if (!cancelled) {
      timer = setTimeout(poll, 1000);
    }
  }

  poll();

  return () => {
    cancelled = true;
    clearTimeout(timer);
  };
}, []);

  if (loading && !overview) {
    return <main className="page"><p>Connecting to your local cluster...</p></main>;
  }

  const hpa = overview?.hpa;
  const readyNodes = cluster?.nodes?.filter((node) => node.ready).length ?? 0;
  const cpu = hpa?.current_cpu_utilization_percent;
  const target = hpa?.target_cpu_utilization_percent;

  return (
    <main className="page">
      <header className="topbar">
        <div>
          <p className="eyebrow">LOCAL KUBERNETES LAB</p>
          <h1>KubeScale<span> / </span>Dashboard</h1>
          <p className="muted">Observe your Kind cluster in real time.</p>
        </div>
        <button className="refresh-button" onClick={refresh}>↻ Refresh</button>
      </header>

      <section className="cluster-strip">
        <span className="status-dot" />
        <strong>{cluster?.cluster ?? "kubescale"}</strong>
        <span className="muted">Context: {cluster?.context ?? "kind-kubescale"}</span>
        <span className="strip-spacer" />
        <span className="pill">{readyNodes}/{cluster?.node_count ?? 0} nodes ready</span>
      </section>

      {error && <div className="error-banner">{error}</div>}

      <section className="stats-grid">
        <StatCard
          label="Ready replicas"
          value={`${overview?.ready_replicas ?? 0} / ${overview?.desired_replicas ?? 0}`}
          detail="Application Pods ready"
        />
        <StatCard
          label="CPU utilization"
          value={cpu == null ? "—" : `${cpu}%`}
          detail={`HPA target: ${target ?? "—"}%`}
        />
        <StatCard
          label="Autoscaling range"
          value={`${hpa?.min_replicas ?? "—"} – ${hpa?.max_replicas ?? "—"}`}
          detail={`Desired replicas: ${hpa?.desired_replicas ?? "—"}`}
        />
        <StatCard
          label="Application version"
          value={overview?.image?.split(":").pop() ?? "—"}
          detail={overview?.deployment ?? "Deployment status"}
        />
      </section>

      <section className="content-grid">
        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Cluster nodes</h2>
              <p className="muted">Control plane and worker nodes</p>
            </div>
            <span className="pill">{readyNodes} healthy</span>
          </div>
          <div className="node-list">
            {(cluster?.nodes ?? []).map((node) => (
              <div className="node-row" key={node.name}>
                <div className="node-icon">▦</div>
                <div className="node-info">
                  <strong>{node.name}</strong>
                  <span className="muted">
                    {node.role} · {node.architecture} · {node.kubernetes_version}
                  </span>
                </div>
                <span className={`state ${node.ready ? "healthy" : "unhealthy"}`}>
                  {node.ready ? "Ready" : "Not Ready"}
                </span>
              </div>
            ))}
          </div>
        </article>

        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Autoscaling</h2>
              <p className="muted">Horizontal Pod Autoscaler</p>
            </div>
            <span className="pill">CPU based</span>
          </div>
          <div className="autoscale-number">
            <strong>{hpa?.current_replicas ?? 0}</strong>
            <span className="muted">current replicas</span>
          </div>
          <div className="scale-track">
            <div
              className="scale-fill"
              style={{
                width: `${Math.min(
                  100,
                  ((hpa?.current_replicas ?? 0) /
                    Math.max(1, hpa?.max_replicas ?? 1)) * 100
                )}%`,
              }}
            />
          </div>
          <div className="scale-labels">
            <span>Min {hpa?.min_replicas ?? "—"}</span>
            <span>Max {hpa?.max_replicas ?? "—"}</span>
          </div>
          <p className="muted autoscale-note">
            CPU utilization is measured against the HPA target. The HPA may
            take time to respond to changes in workload.
          </p>
        </article>
      </section>

      <section className="panel pod-panel">
        <div className="panel-heading">
          <div>
            <h2>Application Pods</h2>
            <p className="muted">
              Namespace: {pods?.namespace ?? "kubescale"} · Live cluster data
            </p>
          </div>
          <span className="pill">{pods?.count ?? 0} Pods</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Pod</th>
                <th>Status</th>
                <th>Node</th>
                <th>Image</th>
                <th>Restarts</th>
              </tr>
            </thead>
            <tbody>
              {(pods?.pods ?? []).map((pod) => (
                <tr key={pod.name}>
                  <td className="pod-name">{pod.name}</td>
                  <td>
                    <span className={`state ${pod.ready ? "healthy" : "unhealthy"}`}>
                      {pod.ready ? "Ready" : pod.phase}
                    </span>
                  </td>
                  <td>{pod.node}</td>
                  <td>{pod.image}</td>
                  <td>{pod.restarts}</td>
                </tr>
              ))}
              {pods?.count === 0 && (
                <tr><td colSpan="5">No Pods found in this namespace.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <footer className="footer">
        <span>Local only · Dashboard API on 127.0.0.1:8080</span>
        <span>
          {lastUpdated
            ? `Last updated ${lastUpdated.toLocaleTimeString()}`
            : "Waiting for data"}
        </span>
      </footer>
    </main>
  );
}
