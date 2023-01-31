import type { MonthTotal } from "../api";
import { formatMoney, monthLabel } from "../money";

type Props = { months: MonthTotal[]; selected: string; onSelect: (month: string) => void };

const HEIGHT = 180;

export const MonthlyChart = ({ months, selected, onSelect }: Props) => {
  const max = Math.max(1, ...months.flatMap((m) => [Number(m.income), Number(m.expense)]));
  const bar = (value: string) => `${(Number(value) / max) * HEIGHT}px`;

  return (
    <section className="card">
      <h2>Income and spending by month</h2>
      <div className="chart" style={{ height: HEIGHT + 24 }}>
        {months.map((m) => (
          <button
            key={m.month}
            className={`chart-month ${m.month === selected ? "selected" : ""}`}
            onClick={() => onSelect(m.month)}
            title={`Income ${formatMoney(m.income)}\nSpent ${formatMoney(m.expense)}\nNet ${formatMoney(m.net)}`}
          >
            <span className="bars" style={{ height: HEIGHT }}>
              <span className="bar income" style={{ height: bar(m.income) }} />
              <span className="bar expense" style={{ height: bar(m.expense) }} />
            </span>
            <span className="chart-label">{monthLabel(m.month)}</span>
          </button>
        ))}
      </div>
      <div className="legend">
        <span><i className="dot income" /> Income</span>
        <span><i className="dot expense" /> Spending</span>
      </div>
    </section>
  );
};
