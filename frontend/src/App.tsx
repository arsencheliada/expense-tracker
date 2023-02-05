import { useCallback, useEffect, useState } from "react";
import { api, type Category, type CategoryTotal, type MonthTotal, type Page, type Transaction } from "./api";
import { CategoryBreakdown } from "./components/CategoryBreakdown";
import { ImportButton } from "./components/ImportButton";
import { MonthlyChart } from "./components/MonthlyChart";
import { TransactionTable } from "./components/TransactionTable";
import { monthTitle } from "./money";

const currentMonth = () => new Date().toISOString().slice(0, 7);

export const App = () => {
  const [years, setYears] = useState<number[]>([]);
  const [year, setYear] = useState(new Date().getFullYear());
  const [month, setMonth] = useState(currentMonth());
  const [categories, setCategories] = useState<Category[]>([]);
  const [months, setMonths] = useState<MonthTotal[]>([]);
  const [breakdown, setBreakdown] = useState<CategoryTotal[]>([]);
  const [page, setPage] = useState<Page<Transaction> | null>(null);
  const [pageNo, setPageNo] = useState(1);
  const [search, setSearch] = useState("");
  const [onlyUncategorized, setOnlyUncategorized] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const refresh = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    api.categories().then(setCategories).catch((e: Error) => setError(e.message));
    api.years().then((ys) => {
      setYears(ys);
      // After the first import, jump to the latest month that has data.
      if (ys.length && !ys.includes(year)) setYear(ys[0]);
    });
  }, [version]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    api.monthly(year).then((ms) => {
      setMonths(ms);
      if (!month.startsWith(String(year))) {
        const withData = ms.filter((m) => Number(m.expense) > 0 || Number(m.income) > 0);
        setMonth(withData.at(-1)?.month ?? `${year}-01`);
      }
    });
  }, [year, version]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    api.byCategory(month).then(setBreakdown);
  }, [month, version]);

  useEffect(() => {
    const timer = setTimeout(() => {
      api
        .transactions({ month, search, uncategorized: onlyUncategorized, page: pageNo })
        .then(setPage)
        .catch((e: Error) => setError(e.message));
    }, 200);
    return () => clearTimeout(timer);
  }, [month, search, onlyUncategorized, pageNo, version]);

  useEffect(() => setPageNo(1), [month, search, onlyUncategorized]);

  const changeCategory = async (tx: Transaction, category: number | null, remember: boolean) => {
    try {
      await api.setCategory(tx.id, category, remember);
      refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save.");
    }
  };

  const pages = page ? Math.ceil(page.count / 100) : 1;

  return (
    <div className="app">
      <header>
        <h1>Expense Tracker</h1>
        <select value={year} onChange={(e) => setYear(Number(e.target.value))}>
          {(years.length ? years : [year]).map((y) => (
            <option key={y}>{y}</option>
          ))}
        </select>
        <ImportButton onImported={refresh} />
      </header>
      {error && (
        <p className="error" onClick={() => setError(null)}>
          {error}
        </p>
      )}

      <div className="grid">
        <MonthlyChart months={months} selected={month} onSelect={setMonth} />
        <CategoryBreakdown month={month} rows={breakdown} />
      </div>

      <section className="card">
        <div className="toolbar">
          <h2>Transactions, {monthTitle(month)}</h2>
          <input placeholder="Search description" value={search} onChange={(e) => setSearch(e.target.value)} />
          <label>
            <input
              type="checkbox"
              checked={onlyUncategorized}
              onChange={(e) => setOnlyUncategorized(e.target.checked)}
            />
            Only uncategorized
          </label>
        </div>
        <TransactionTable transactions={page?.results ?? []} categories={categories} onCategoryChange={changeCategory} />
        {pages > 1 && (
          <div className="pager">
            <button disabled={pageNo === 1} onClick={() => setPageNo(pageNo - 1)}>Previous</button>
            <span className="muted">{pageNo} / {pages}</span>
            <button disabled={pageNo === pages} onClick={() => setPageNo(pageNo + 1)}>Next</button>
          </div>
        )}
      </section>
    </div>
  );
};
