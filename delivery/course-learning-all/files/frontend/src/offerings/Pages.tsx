export function Pages({
  page,
  total,
  change,
}: {
  page: number;
  total: number;
  change: (n: number) => void;
}) {
  return total > 20 ? (
    <div className="oc-row">
      <button disabled={page === 1} onClick={() => change(page - 1)}>
        上一页
      </button>
      {page} / {Math.ceil(total / 20)}
      <button disabled={page * 20 >= total} onClick={() => change(page + 1)}>
        下一页
      </button>
    </div>
  ) : null;
}
