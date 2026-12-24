/** The catalogue. */

import { CreateForm } from "../components/CreateForm";
import type { Column } from "../components/DataTable";
import { ListPage } from "../components/ListPage";
import type { FieldSpec } from "../components/RecordForm";
import { formatMoney } from "../lib/format";
import type { Product } from "../lib/types";

const COLUMNS: Column<Product>[] = [
  { header: "Product", cell: (product) => product.name },
  { header: "SKU", cell: (product) => product.sku },
  { header: "Category", cell: (product) => product.category, minor: true },
  { header: "Price", cell: (product) => formatMoney(product.unit_price, product.currency), numeric: true },
];

const FIELDS: FieldSpec[] = [
  { name: "name", label: "Name" },
  { name: "sku", label: "SKU", hint: "The code every channel uses for this product" },
  { name: "category", label: "Category" },
  { name: "unit_price", label: "Price in taka", type: "number" },
];

export function ProductsPage() {
  return (
    <ListPage
      title="Products"
      path="/products"
      columns={COLUMNS}
      add={{
        label: "Add product",
        form: (close) => (
          <CreateForm path="/products" fields={FIELDS} submitLabel="Add product" done="Product added" onDone={close} />
        ),
      }}
      empty="No products yet. Add one, or import a file."
    />
  );
}
