import { useState } from "react";
import type { Category, Transaction } from "../api";
import { formatMoney } from "../money";

type Props = {
  transactions: Transaction[];
  categories: Category[];
  onCategoryChange: (tx: Transaction, category: number | null, remember: boolean) => Promise<void>;
};

export const TransactionTable = ({ transactions, categories, onCategoryChange }: Props) => {
  const [remember, setRemember] = useState(true);

  if (transactions.length === 0) return <p className="muted empty">No transactions. Import a CSV to start.</p>;

  return (
    <>
      <label className="remember">
        <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
        When I change a category, use it for this merchant from now on
      </label>
      <table>
        <thead>
          <tr>
            <th>Date</th>
            <th>Description</th>
            <th>Category</th>
            <th className="right">Amount</th>
          </tr>
        </thead>
        <tbody>
          {transactions.map((tx) => (
            <tr key={tx.id}>
              <td className="muted">{new Date(tx.date).toLocaleDateString("en-GB")}</td>
              <td>{tx.description}</td>
              <td>
                <select
                  className={tx.category ? "" : "uncategorized"}
                  value={tx.category ?? ""}
                  onChange={(e) => onCategoryChange(tx, e.target.value ? Number(e.target.value) : null, remember)}
                >
                  <option value="">Uncategorized</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </td>
              <td className={`right ${Number(tx.amount) > 0 ? "positive" : ""}`}>{formatMoney(tx.amount)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
};
