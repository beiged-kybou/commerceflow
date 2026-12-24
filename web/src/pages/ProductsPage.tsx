/** The catalogue and what is on the shelf. */

import { useState } from "react";
import { useSearchParams } from "react-router";

import { Choice } from "../components/Choice";
import { CrateMeter } from "../components/CrateMeter";
import { CreateForm } from "../components/CreateForm";
import type { Column } from "../components/DataTable";
import { ListPage } from "../components/ListPage";
import type { FieldSpec } from "../components/RecordForm";
import { SheetButton } from "../components/SheetButton";
import { countOf, formatMoney, formatNumber, formatTime } from "../lib/format";
import { usePage } from "../lib/hooks";
import { MANAGERS, useHasRole } from "../lib/roles";
import type { Product, StockMovement } from "../lib/types";

const MOVEMENTS_SHOWN = 6;

const FILTERS = [
  { value: "", label: "All" },
  { value: "true", label: "Running out" },
];

const FIELDS: FieldSpec[] = [
  { name: "name", label: "Name" },
  { name: "sku", label: "SKU", hint: "The code every channel uses for this product" },
  { name: "category", label: "Category" },
  { name: "unit_price", label: "Price in taka", type: "number" },
];

function StockCell({ stock }: Product) {
  if (!stock) return <span className="fine-print">Not counted</span>;
  const isLow = stock.available <= stock.reorder_level;
  return (
    <span className="stock">
      <CrateMeter units={stock.available} isLow={isLow} />
      {formatNumber(stock.available)}
    </span>
  );
}

const COLUMNS: Column<Product>[] = [
  { header: "Product", cell: (product) => product.name },
  { header: "SKU", cell: (product) => product.sku, minor: true },
  { header: "Category", cell: (product) => product.category, minor: true },
  { header: "Price", cell: (product) => formatMoney(product.unit_price, product.currency), numeric: true },
  { header: "Available", cell: (product) => <StockCell {...product} />, numeric: true },
];

/** The stock in one sentence. */
function describe({ stock }: Product): string {
  if (!stock) return "Nobody has counted this product yet, so its stock is not tracked.";
  const shelf = `${countOf(stock.on_hand, "unit")} on the shelf, ${formatNumber(stock.reserved)} set aside for orders.`;
  if (stock.available < 0) return `${shelf} ${countOf(-stock.available, "unit")} short.`;
  return stock.available <= stock.reorder_level ? `${shelf} Time to reorder.` : shelf;
}

/** The latest changes to the shelf. */
function Movements({ productId }: { productId: string }) {
  const { data } = usePage<StockMovement>(`/products/${productId}/stock/movements`, { limit: MOVEMENTS_SHOWN });
  return (
    <ul className="order-lines fine-print">
      {data?.items.map((movement) => (
        <li key={movement.id}>
          <span>
            {formatTime(movement.created_at)}, {movement.reason}
          </span>
          <span>
            {movement.change > 0 ? "+" : ""}
            {movement.change}
          </span>
        </li>
      ))}
    </ul>
  );
}

function StockDetail({ product }: { product: Product }) {
  const mayCount = useHasRole(MANAGERS);
  const { on_hand = 0, reorder_level = 10 } = product.stock ?? {};
  const fields: FieldSpec[] = [
    { name: "on_hand", label: "Units on the shelf", type: "count", initial: String(on_hand) },
    { name: "reorder_level", label: "Warn me at", type: "count", initial: String(reorder_level), hint: "Units still available" },
  ];
  return (
    <>
      <p>{describe(product)}</p>
      {mayCount && <Movements productId={product.id} />}
      {mayCount && (
        <div className="actions">
          <SheetButton label="Count stock">
            {(close) => (
              <CreateForm path={`/products/${product.id}/stock`} fields={fields} submitLabel="Save count" done="Count saved" onDone={close} />
            )}
          </SheetButton>
        </div>
      )}
    </>
  );
}

export function ProductsPage() {
  const [params] = useSearchParams();
  const [lowOnly, setLowOnly] = useState(params.has("low") ? "true" : "");
  const mayAdd = useHasRole(MANAGERS);
  return (
    <ListPage
      title="Products"
      path="/products"
      query={{ low_stock: lowOnly }}
      columns={COLUMNS}
      detail={(product) => <StockDetail product={product} />}
      filters={<Choice label="Stock" options={FILTERS} value={lowOnly} onChange={setLowOnly} />}
      add={
        mayAdd
          ? {
              label: "Add product",
              form: (close) => (
                <CreateForm path="/products" fields={FIELDS} submitLabel="Add product" done="Product added" onDone={close} />
              ),
            }
          : undefined
      }
      empty={lowOnly ? "Every shelf is well filled." : "No products yet. Add one, or import a file."}
    />
  );
}
