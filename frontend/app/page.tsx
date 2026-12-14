"use client";

import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_STURM_API_URL ?? "http://127.0.0.1:8000/api/v1";

type Employee = {
  id: string;
  name: string;
  role: string;
  description: string;
  status: string;
  requires_approval: boolean;
  provider_name: string | null;
  model_name: string | null;
};

type EmployeeTemplate = { id: string; name: string; role: string; description: string };

type Task = {
  id: string;
  title: string;
  description: string;
  employee_id: string | null;
  status: string;
  priority: string;
  result: string | null;
  error: string | null;
};

type Workflow = { id: string; name: string; description: string; status: string; steps: Array<{ action: string; title?: string }> };

type Approval = { id: string; task_id: string; title: string; result_snapshot: string; status: string; decision_note: string | null };

type Provider = {
  id?: string;
  name: string;
  base_url: string;
  model: string;
  enabled: boolean;
  configured: boolean;
  is_default: boolean;
  source: string;
};

type Summary = {
  active_employees: number;
  pending_tasks: number;
  active_tasks: number;
  completed_tasks: number;
  pending_approvals: number;
};

type Section = "Overview" | "AI Employees" | "Tasks" | "Workflows" | "Approvals" | "AI Providers";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const headers = new Headers(options?.headers);
  if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export default function DashboardPage() {
  const [section, setSection] = useState<Section>("Overview");
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [employeeTemplates, setEmployeeTemplates] = useState<EmployeeTemplate[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [summary, setSummary] = useState<Summary>({
    active_employees: 0, pending_tasks: 0, active_tasks: 0, completed_tasks: 0, pending_approvals: 0,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [employeeData, taskData, providerData, summaryData, workflowData, approvalData, templateData] = await Promise.all([
        request<Employee[]>("/employees"),
        request<Task[]>("/tasks"),
        request<{ providers: Provider[] }>("/ai/providers"),
        request<Summary>("/dashboard/summary"),
        request<Workflow[]>("/workflows"),
        request<Approval[]>("/approvals"),
        request<EmployeeTemplate[]>("/employees/templates"),
      ]);
      setEmployees(employeeData);
      setEmployeeTemplates(templateData);
      setTasks(taskData);
      setProviders(providerData.providers);
      setSummary(summaryData);
      setWorkflows(workflowData);
      setApprovals(approvalData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not connect to STURM API");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void loadData(); }, [loadData]);

  async function createEmployee(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    setSaving(true);
    setError("");
    try {
      await request<Employee>("/employees", {
        method: "POST",
        body: JSON.stringify({
          name: form.get("name"),
          role: form.get("role"),
          description: form.get("description"),
          instructions: form.get("instructions"),
          provider_name: form.get("provider_name") || null,
          model_name: form.get("model_name") || null,
          requires_approval: form.get("requires_approval") === "on",
        }),
      });
      formElement.reset();
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Employee could not be created");
    } finally {
      setSaving(false);
    }
  }

  async function updateEmployee(employee: Employee, changes: Partial<Employee>) {
    setError("");
    try {
      await request<Employee>(`/employees/${employee.id}`, {
        method: "PATCH",
        body: JSON.stringify(changes),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Employee could not be updated");
    }
  }

  async function addEmployeeTemplate(template: EmployeeTemplate) {
    setSaving(true);
    setError("");
    try {
      await request<Employee>(`/employees/templates/${template.id}`, { method: "POST" });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Template could not be added");
    } finally {
      setSaving(false);
    }
  }

  async function createTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const employeeId = String(form.get("employee_id") ?? "");
    setSaving(true);
    setError("");
    try {
      await request<Task>("/tasks", {
        method: "POST",
        body: JSON.stringify({
          title: form.get("title"),
          description: form.get("description"),
          priority: form.get("priority"),
          employee_id: employeeId || null,
        }),
      });
      formElement.reset();
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Task could not be created");
    } finally {
      setSaving(false);
    }
  }

  async function changeTaskStatus(task: Task, status: string) {
    setError("");
    try {
      await request<Task>(`/tasks/${task.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Task could not be updated");
    }
  }

  async function createWorkflow(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const employeeId = String(form.get("employee_id") ?? "");
    setSaving(true);
    setError("");
    try {
      await request<Workflow>("/workflows", {
        method: "POST",
        body: JSON.stringify({
          name: form.get("name"),
          description: form.get("description"),
          steps: [{
            action: "create_task",
            title: form.get("task_title"),
            description: form.get("task_description"),
            employee_id: employeeId || null,
            priority: form.get("priority"),
          }],
        }),
      });
      formElement.reset();
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Workflow could not be created");
    } finally {
      setSaving(false);
    }
  }

  async function runWorkflow(workflow: Workflow) {
    setSaving(true);
    setError("");
    try {
      await request(`/workflows/${workflow.id}/run`, { method: "POST" });
      await loadData();
      setSection("Tasks");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Workflow execution failed");
    } finally {
      setSaving(false);
    }
  }

  async function createProvider(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    setSaving(true);
    setError("");
    try {
      await request<Provider>("/ai/providers", {
        method: "POST",
        body: JSON.stringify({
          name: form.get("name"),
          base_url: form.get("base_url"),
          api_key: form.get("api_key"),
          model: form.get("model"),
          enabled: true,
          is_default: form.get("is_default") === "on",
        }),
      });
      formElement.reset();
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Provider could not be connected");
    } finally {
      setSaving(false);
    }
  }

  async function setDefaultProvider(provider: Provider) {
    if (!provider.id) return;
    setError("");
    try {
      await request(`/ai/providers/${provider.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_default: true }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Default provider could not be changed");
    }
  }

  async function removeProvider(provider: Provider) {
    if (!provider.id) return;
    setError("");
    try {
      await request(`/ai/providers/${provider.id}`, { method: "DELETE" });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Provider could not be removed");
    }
  }

  async function decideApproval(approval: Approval, decision: "approved" | "rejected") {
    setSaving(true);
    setError("");
    try {
      await request(`/approvals/${approval.id}/decision`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval could not be processed");
    } finally {
      setSaving(false);
    }
  }

  async function toggleWorkflow(workflow: Workflow) {
    setError("");
    try {
      await request(`/workflows/${workflow.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: workflow.status === "enabled" ? "paused" : "enabled" }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Workflow could not be updated");
    }
  }

  async function runTask(task: Task) {
    setSaving(true);
    setError("");
    try {
      await request<Task>(`/tasks/${task.id}/run`, { method: "POST" });
      await loadData();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Task execution failed";
      await loadData();
      setError(message);
    } finally {
      setSaving(false);
    }
  }

  const navItems: Section[] = ["Overview", "AI Employees", "Tasks", "Workflows", "Approvals", "AI Providers"];

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">S</span><span>STURM</span></div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="nav">
          {navItems.map((item) => (
            <button key={item} className={section === item ? "nav-item active" : "nav-item"} onClick={() => setSection(item)}>
              <span className="nav-symbol">{item === "Overview" ? "⌂" : item === "AI Employees" ? "◇" : item === "Tasks" ? "▤" : item === "Workflows" ? "↗" : item === "Approvals" ? "✓" : "⌘"}</span>
              {item}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="connection"><span className="dot" /> Local workspace</div>
          <div className="sidebar-caption">Provider-independent AI operations</div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div><div className="eyebrow">STURM / WORKSPACE</div><div className="page-name">{section}</div></div>
          <button className="refresh-button" onClick={() => void loadData()} disabled={loading}>↻ <span>Refresh</span></button>
        </header>

        {error && <div className="error-banner">{error}</div>}
        {loading && <div className="loading-line">Syncing workspace data…</div>}

        {section === "Overview" && (
          <>
            <div className="welcome">
              <div><div className="eyebrow">COMMAND CENTER</div><h1>Your AI workforce,<br />under your control.</h1><p>Manage employees, assign work, and supervise execution from one workspace.</p></div>
              <div className="welcome-mark">S<span>YSTEM</span></div>
            </div>
            <section className="stats-grid">
              <Stat label="Active employees" value={summary.active_employees} hint="Ready in your workspace" />
              <Stat label="Pending tasks" value={summary.pending_tasks} hint="Waiting to be handled" />
              <Stat label="In progress" value={summary.active_tasks} hint="Currently being worked on" />
              <Stat label="Completed tasks" value={summary.completed_tasks} hint="Finished work items" />
              <Stat label="Awaiting approval" value={summary.pending_approvals} hint="Needs your review" />
            </section>
            <section className="content-section">
              <div className="section-heading"><div><div className="eyebrow">OPERATIONS</div><h2>Recent tasks</h2></div><button className="text-button" onClick={() => setSection("Tasks")}>View all ↗</button></div>
              {tasks.length === 0 ? <Empty title="Your task queue is clear" detail="Create your first task and assign it to an AI employee when ready." /> : <div className="list-card">{tasks.slice(0, 5).map((task) => <TaskRow key={task.id} task={task} employees={employees} />)}</div>}
            </section>
          </>
        )}

        {section === "AI Employees" && (
          <section className="content-section first-section">
            <div className="section-heading"><div><div className="eyebrow">YOUR TEAM</div><h1>AI Employees</h1><p className="section-description">Create specialized digital workers with clear responsibilities and instructions.</p></div></div>
            <div className="template-section">
              <div className="template-heading"><strong>Start with a role template</strong><span>10 ready-made employee profiles</span></div>
              <div className="template-grid">{employeeTemplates.map((template) => <article className="template-card" key={template.id}><div className="template-card-top"><strong>{template.name}</strong><span>{template.role}</span></div><p>{template.description}</p><button className="text-button" disabled={saving} onClick={() => void addEmployeeTemplate(template)}>Add to team +</button></article>)}</div>
            </div>
            <div className="two-column">
              <div className="list-card employee-list">
                {employees.length === 0 ? <Empty title="No employees yet" detail="Create your first employee using the form." /> : employees.map((employee) => <div className="employee-row" key={employee.id}><div className="avatar">{employee.name.slice(0, 1).toUpperCase()}</div><div className="employee-info"><strong>{employee.name}</strong><span>{employee.role}{employee.requires_approval ? " · Human review" : ""}</span></div><span className={employee.status === "active" ? "status-pill online" : "status-pill"}>{employee.status}</span><div className="employee-actions"><button className="quiet-button" onClick={() => void updateEmployee(employee, { status: employee.status === "active" ? "paused" : "active" })}>{employee.status === "active" ? "Pause" : "Activate"}</button><button className="quiet-button" onClick={() => void updateEmployee(employee, { requires_approval: !employee.requires_approval })}>{employee.requires_approval ? "Review on" : "Review off"}</button></div></div>)}
              </div>
              <form className="form-card" onSubmit={createEmployee}>
                <div className="form-title">Create an employee</div>
                <label>Name<input name="name" placeholder="e.g. Research Analyst" minLength={2} maxLength={120} required /></label>
                <label>Role<input name="role" placeholder="e.g. Research" minLength={2} maxLength={80} required /></label>
                <label>Description<textarea name="description" placeholder="What is this employee responsible for?" rows={3} /></label>
                <label>Instructions<textarea name="instructions" placeholder="Describe how this employee should work…" rows={4} /></label>
                <label>Preferred provider<select name="provider_name"><option value="">Workspace default</option>{providers.filter((provider) => provider.enabled).map((provider) => <option key={provider.name} value={provider.name}>{provider.name} · {provider.model}</option>)}</select></label>
                <label>Model override (optional)<input name="model_name" placeholder="Use provider default model" maxLength={120} /></label>
                <label className="checkbox-label"><input type="checkbox" name="requires_approval" /> Require human approval before completing tasks</label>
                <button className="primary" disabled={saving}>{saving ? "Creating…" : "Create employee"}</button>
              </form>
            </div>
          </section>
        )}

        {section === "Tasks" && (
          <section className="content-section first-section">
            <div className="section-heading"><div><div className="eyebrow">WORK QUEUE</div><h1>Tasks</h1><p className="section-description">Create tasks, assign employees, and track their status.</p></div></div>
            <div className="two-column">
              <div className="list-card task-list">
                {tasks.length === 0 ? <Empty title="No tasks created" detail="Add a task to start organizing work." /> : tasks.map((task) => <div className="task-card" key={task.id}><div className="task-card-top"><strong>{task.title}</strong><span className={`priority ${task.priority}`}>{task.priority}</span></div><p>{task.description || "No description provided."}</p><div className="task-card-bottom"><span>{employees.find((employee) => employee.id === task.employee_id)?.name ?? "Unassigned"}</span><div className="task-actions">{task.status === "awaiting_approval" ? <span className="status-pill">Awaiting approval</span> : <select aria-label="Task status" value={task.status} onChange={(event) => void changeTaskStatus(task, event.target.value)}><option value="pending">Pending</option><option value="in_progress">In progress</option><option value="completed">Completed</option><option value="failed">Failed</option><option value="cancelled">Cancelled</option></select>}<button className="run-button" disabled={saving || !task.employee_id || !["pending", "failed"].includes(task.status)} onClick={() => void runTask(task)}>Run with AI</button></div></div>{task.result && <div className="task-result"><strong>Employee result</strong><p>{task.result}</p></div>}{task.error && <div className="task-error">{task.error}</div>}</div>)}
              </div>
              <form className="form-card" onSubmit={createTask}>
                <div className="form-title">Create a task</div>
                <label>Task title<input name="title" placeholder="What needs to be done?" minLength={2} maxLength={200} required /></label>
                <label>Description<textarea name="description" placeholder="Add context and expected result…" rows={4} /></label>
                <label>Assign employee<select name="employee_id"><option value="">Unassigned</option>{employees.filter((employee) => employee.status === "active").map((employee) => <option key={employee.id} value={employee.id}>{employee.name} · {employee.role}</option>)}</select></label>
                <label>Priority<select name="priority"><option value="normal">Normal</option><option value="low">Low</option><option value="high">High</option><option value="urgent">Urgent</option></select></label>
                <button className="primary" disabled={saving}>{saving ? "Creating…" : "Create task"}</button>
              </form>
            </div>
          </section>
        )}

        {section === "Workflows" && (
          <section className="content-section first-section">
            <div className="section-heading"><div><div className="eyebrow">AUTOMATION BUILDER</div><h1>Workflows</h1><p className="section-description">Build repeatable task flows that run deterministically without requiring an AI model.</p></div></div>
            <div className="two-column">
              <div className="list-card workflow-list">
                {workflows.length === 0 ? <Empty title="No workflows yet" detail="Create a workflow to automatically generate and assign tasks." /> : workflows.map((workflow) => <div className="workflow-row" key={workflow.id}><div className="workflow-icon">↗</div><div className="employee-info"><strong>{workflow.name}</strong><span>{workflow.description || `${workflow.steps.length} configured step(s)`}</span><small>{workflow.steps.length} step(s)</small></div><div className="workflow-actions"><span className={workflow.status === "enabled" ? "status-pill online" : "status-pill"}>{workflow.status}</span><button className="run-button" disabled={saving || workflow.status !== "enabled"} onClick={() => void runWorkflow(workflow)}>Run</button><button className="quiet-button" onClick={() => void toggleWorkflow(workflow)}>{workflow.status === "enabled" ? "Pause" : "Enable"}</button></div></div>)}
              </div>
              <form className="form-card" onSubmit={createWorkflow}>
                <div className="form-title">Create a workflow</div>
                <label>Workflow name<input name="name" placeholder="e.g. Weekly research brief" minLength={2} maxLength={120} required /></label>
                <label>Description<textarea name="description" placeholder="What should this workflow achieve?" rows={2} /></label>
                <div className="form-divider">STEP 1 · CREATE TASK</div>
                <label>Task title<input name="task_title" placeholder="e.g. Prepare weekly report" minLength={2} maxLength={200} required /></label>
                <label>Task instructions<textarea name="task_description" placeholder="Describe the task…" rows={3} /></label>
                <label>Assign employee<select name="employee_id"><option value="">Unassigned</option>{employees.filter((employee) => employee.status === "active").map((employee) => <option key={employee.id} value={employee.id}>{employee.name}</option>)}</select></label>
                <label>Priority<select name="priority"><option value="normal">Normal</option><option value="low">Low</option><option value="high">High</option><option value="urgent">Urgent</option></select></label>
                <button className="primary" disabled={saving}>{saving ? "Saving…" : "Create workflow"}</button>
              </form>
            </div>
          </section>
        )}

        {section === "Approvals" && (
          <section className="content-section first-section">
            <div className="section-heading"><div><div className="eyebrow">HUMAN CONTROL</div><h1>Approvals</h1><p className="section-description">Review AI employee outputs before they are marked complete.</p></div></div>
            <div className="list-card approval-list">
              {approvals.length === 0 ? <Empty title="Nothing needs approval" detail="When an employee has human review enabled, completed outputs will appear here." /> : approvals.map((approval) => <article className="approval-card" key={approval.id}><div className="approval-top"><div><strong>{approval.title}</strong><span>Task ID · {approval.task_id.slice(0, 8)}</span></div><span className="status-pill">{approval.status}</span></div><div className="approval-output">{approval.result_snapshot}</div><div className="approval-actions"><button className="quiet-button" disabled={saving} onClick={() => void decideApproval(approval, "rejected")}>Reject</button><button className="primary" disabled={saving} onClick={() => void decideApproval(approval, "approved")}>Approve result</button></div></article>)}
            </div>
          </section>
        )}

        {section === "AI Providers" && (
          <section className="content-section first-section">
            <div className="section-heading"><div><div className="eyebrow">MODEL CONNECTIONS</div><h1>AI Providers</h1><p className="section-description">Connected provider metadata. Credentials remain on the backend.</p></div></div>
            <div className="provider-layout">
              <div className="list-card provider-list">
                {providers.length === 0 ? <Empty title="No AI providers configured" detail="Connect a provider using the secure form." /> : providers.map((provider) => <div className="provider-row" key={provider.name}><div className="provider-icon">✳</div><div className="employee-info"><strong>{provider.name} {provider.is_default && <span className="default-label">DEFAULT</span>}</strong><span>{provider.model} · {provider.source}</span><small>{provider.base_url}</small></div><span className={provider.enabled ? "status-pill online" : "status-pill"}>{provider.enabled ? "Enabled" : "Disabled"}</span>{provider.id && <div className="provider-actions">{!provider.is_default && <button className="quiet-button" onClick={() => void setDefaultProvider(provider)}>Set default</button>}<button className="quiet-button danger-button" onClick={() => void removeProvider(provider)}>Remove</button></div>}</div>)}
              </div>
              <form className="form-card" onSubmit={createProvider}>
                <div className="form-title">Connect an AI provider</div>
                <label>Provider name<input name="name" placeholder="e.g. openai, compatible-proxy, local" minLength={2} maxLength={100} required /></label>
                <label>API base URL (OpenAI-compatible)<input name="base_url" type="url" placeholder="https://api.example.com/v1 or http://localhost:1234/v1" required /></label>
                <label>API key<input name="api_key" type="password" autoComplete="off" placeholder="Paste provider API key" minLength={3} required /></label>
                <label>Model name<input name="model" placeholder="e.g. gpt-4o-mini" required /></label>
                <label className="checkbox-label"><input type="checkbox" name="is_default" /> Make this the default provider</label>
                <button className="primary" disabled={saving}>{saving ? "Connecting…" : "Connect provider"}</button>
              </form>
            </div>
            <div className="notice"><strong>Credential security</strong><span>API keys are sent directly to the STURM backend and encrypted before they are saved. They are never returned to the browser. For local development, STURM creates a local vault key automatically; protect that key file and your database backup.</span></div>
          </section>
        )}

        <footer className="footer">STURM · Local MVP workspace · AI-provider independent by design</footer>
      </main>
    </div>
  );
}

function Stat({ label, value, hint }: { label: string; value: number; hint: string }) {
  return <article className="stat-card"><div className="stat-label">{label}</div><div className="stat-value">{value}</div><div className="stat-hint">{hint}</div></article>;
}

function Empty({ title, detail }: { title: string; detail: string }) {
  return <div className="empty"><div className="empty-icon">◇</div><strong>{title}</strong><p>{detail}</p></div>;
}

function TaskRow({ task, employees }: { task: Task; employees: Employee[] }) {
  const employee = employees.find((item) => item.id === task.employee_id);
  return <div className="task-row"><div className="task-row-icon">▤</div><div className="task-row-info"><strong>{task.title}</strong><span>{employee?.name ?? "Unassigned"}</span></div><span className="status-pill">{task.status.replace("_", " ")}</span></div>;
}
