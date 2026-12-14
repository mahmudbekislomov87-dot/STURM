const metrics = [
  { label: "AI Employees", value: "0", note: "No agents created yet" },
  { label: "Active Workflows", value: "0", note: "Automation engine not connected" },
  { label: "Tasks Completed", value: "0", note: "Activity will appear here" },
];

export default function DashboardPage() {
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">S</span> STURM</div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="nav">
          <div className="nav-item active">Overview</div>
          <div className="nav-item">AI Employees</div>
          <div className="nav-item">Workflows</div>
          <div className="nav-item">Tasks</div>
        </nav>
        <div className="nav-label">MANAGEMENT</div>
        <nav className="nav">
          <div className="nav-item">Integrations</div>
          <div className="nav-item">AI Providers</div>
          <div className="nav-item">Approvals</div>
          <div className="nav-item">Settings</div>
        </nav>
      </aside>
      <main className="main">
        <div className="topbar">
          <div className="eyebrow">Command center / Overview</div>
          <div className="status"><span className="dot" /> Foundation preview</div>
        </div>
        <h1>Your work, intelligently organized.</h1>
        <p className="subtitle">A single command center for your AI employees, workflows, and operations.</p>
        <section className="grid" style={{ marginTop: 32 }}>
          {metrics.map((metric) => (
            <article className="card" key={metric.label}>
              <div className="card-label">{metric.label}</div>
              <div className="card-value">{metric.value}</div>
              <div className="card-note">{metric.note}</div>
            </article>
          ))}
        </section>
        <section className="section">
          <div className="section-head"><h2>Workspace activity</h2><span className="tag">LIVE DATA — NOT CONNECTED</span></div>
          <div className="empty">
            <div>
              <h3>Your command center is ready for its first employee.</h3>
              <p>Next, we will build the provider-independent AI gateway and employee foundation. Every agent will have clear permissions, visible task steps, and approval gates for sensitive actions.</p>
            </div>
            <button className="primary" disabled>Coming in next phase</button>
          </div>
        </section>
        <div className="footer">STURM · Early foundation build · Secure by design, AI-provider independent.</div>
      </main>
    </div>
  );
}
