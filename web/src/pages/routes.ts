/** Every page with its address and the roles that may open it. */

import type { ComponentType } from "react";

import { ADMINS, EVERYONE, MANAGERS, STAFF } from "../lib/roles";
import { ActivationsPage } from "./ActivationsPage";
import { CustomersPage } from "./CustomersPage";
import { EventsPage } from "./EventsPage";
import { ImportsPage } from "./ImportsPage";
import { InboxPage } from "./inbox/InboxPage";
import { LeadsPage } from "./LeadsPage";
import { OrdersPage } from "./orders/OrdersPage";
import { OverviewPage } from "./OverviewPage";
import { ProductsPage } from "./ProductsPage";
import { TasksPage } from "./TasksPage";

interface PageRoute {
  path: string;
  name: string;
  Page: ComponentType;
  roles: string[];
}

export const ROUTES: PageRoute[] = [
  { path: "/", name: "Overview", Page: OverviewPage, roles: EVERYONE },
  { path: "/inbox", name: "Inbox", Page: InboxPage, roles: STAFF },
  { path: "/orders", name: "Orders", Page: OrdersPage, roles: STAFF },
  { path: "/customers", name: "Customers", Page: CustomersPage, roles: STAFF },
  { path: "/products", name: "Products", Page: ProductsPage, roles: EVERYONE },
  { path: "/leads", name: "Leads", Page: LeadsPage, roles: STAFF },
  { path: "/activations", name: "Activations", Page: ActivationsPage, roles: STAFF },
  { path: "/tasks", name: "Tasks", Page: TasksPage, roles: STAFF },
  { path: "/imports", name: "Imports", Page: ImportsPage, roles: MANAGERS },
  { path: "/events", name: "Events", Page: EventsPage, roles: ADMINS },
];
