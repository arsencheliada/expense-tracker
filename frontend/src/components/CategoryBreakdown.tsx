import type { CategoryTotal } from "../api";
import { formatMoney, monthTitle } from "../money";

type Props = { month: string; rows: CategoryTotal[] };

export const CategoryBreakdown = ({ month, rows }: Props) => {
  const total = rows.reduce((sum, r) => sum + Number(r.total), 0);

  return (
    <section className="card">
      <h2>
        Spending in {monthTitle(month)} <span className="muted">{formatMoney(total)}</span>
      </h2>
      {rows.length === 0 && <p className="muted">No spending this month.</p>}
      <div className="stack">
        {rows.map((r) => (
          <span key={r.name} style={{ width: `${r.share}%`, background: r.color }} title={r.name} />
        ))}
      </div>
      <ul className="breakdown">
        {rows.map((r) => (
          <li key={r.name}>
            <i className="dot" style={{ background: r.color }} />
            <span className="name">{r.name}</span>
            <span className="muted">{r.share}%</span>
            <strong>{formatMoney(r.total)}</strong>
          </li>
        ))}
      </ul>
    </section>
  );
};
