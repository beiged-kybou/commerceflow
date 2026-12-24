/** Every page with its address and the roles that may open it. */

import type { ComponentType } from "react";

import { CustomersPage } from "./CustomersPage";
import { EventsPage } from "./EventsPage";
import { ImportsPage } from "./ImportsPage";
import { LeadsPage } from "./LeadsPage";
import { OrdersPage } from "./OrdersPage";
import { OverviewPage } from "./OverviewPage";
import { ProductsPage } from "./ProductsPage";
import { TasksPage } from "./TasksPage";

interface PageRoute {
  path: string;
  name: string;
  Page: ComponentType;
  roles: string[];
}

const EVERYONE = ["admin", "manager", "agent", "analyst"];
const STAFF = ["admin", "manager", "agent"];

/** The backend enforces the same rules; this list only hides dead ends. */
export const ROUTES: PageRoute[] = [
  { path: "/", name: "Overview", Page: OverviewPage, roles: EVERYONE },
  { path: "/orders", name: "Orders", Page: OrdersPage, roles: STAFF },
  { path: "/customers", name: "Customers", Page: CustomersPage, roles: STAFF },
  { path: "/products", name: "Products", Page: ProductsPage, roles: EVERYONE },
  { path: "/leads", name: "Leads", Page: LeadsPage, roles: STAFF },
  { path: "/tasks", name: "Tasks", Page: TasksPage, roles: STAFF },
  { path: "/imports", name: "Imports", Page: ImportsPage, roles: ["admin", "manager"] },
  { path: "/events", name: "Events", Page: EventsPage, roles: ["admin"] },
];
