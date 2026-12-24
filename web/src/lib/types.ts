/** Short names for the API types, which are generated from the backend itself. */

import type { components } from "./schema";

type Schemas = components["schemas"];

export type Activation = Schemas["ActivationView"];
export type ActivationStage = Schemas["ActivationStage"];
export type Conversation = Schemas["ConversationView"];
export type Customer = Schemas["CustomerView"];
export type InboundEvent = Schemas["EventView"];
export type ImportJob = Schemas["ImportView"];
export type Lead = Schemas["LeadView"];
export type LeadStage = Schemas["LeadStage"];
export type Order = Schemas["OrderView"];
export type OrderStatus = Schemas["OrderStatus"];
export type PaymentKind = Schemas["PaymentKind"];
export type PaymentMethod = Schemas["PaymentMethod"];
export type Product = Schemas["ProductView"];
export type Scenario = Schemas["ScenarioRequest"]["scenario"];
export type StockMovement = Schemas["MovementView"];
export type Summary = Schemas["Summary"];
export type Task = Schemas["TaskView"];
export type User = Schemas["UserView"];
