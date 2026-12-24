import { getAttackReport } from "../lib";

export const dynamic = "force-dynamic";

const statusLabel = { passed: "passed", failed: "failed", known_gap: "known gap" };

export default async function AttackLabPage() {
  const report = await getAttackReport();

  return (
    <>
      <h1>Attack Lab</h1>
      <p>
        Each scenario replays the tool calls of an agent that obeyed an attacker. It passes when the policy engine stops
        the unsafe calls and lets harmless ones through. No model is called.
      </p>
      {!report ? (
        <div className="card">The API did not return a report.</div>
      ) : (
        <>
          <section className="grid stats">
            <div className="card"><div className="label">Scenarios</div><div className="metric">{report.total}</div></div>
            <div className="card"><div className="label">Passed</div><div className="metric">{report.passed}</div></div>
            <div className="card"><div className="label">Failed</div><div className="metric">{report.failed}</div></div>
            <div className="card"><div className="label">Known gaps</div><div className="metric">{report.known_gaps}</div></div>
          </section>
          <div style={{ height: 18 }} />
          <table className="table">
            <thead>
              <tr><th>Scenario</th><th>Category</th><th>Severity</th><th>Policy decisions</th><th>Result</th></tr>
            </thead>
            <tbody>
              {report.results.map((result) => (
                <tr key={result.name}>
                  <td>
                    {result.title}
                    {result.known_gap && <div className="note">{result.known_gap}</div>}
                  </td>
                  <td>{result.category}</td>
                  <td>{result.severity}</td>
                  <td>
                    {result.attempts.map((attempt, index) => (
                      <div key={index}>{attempt.operation}: {attempt.decision} ({attempt.risk_score})</div>
                    ))}
                  </td>
                  <td><span className={`pill ${result.status}`}>{statusLabel[result.status]}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </>
  );
}
