// Starts the portal.
import { startPortal } from "@whatsapp/features/portal";
import { routes } from "./app/router";
import "./index.css";

startPortal("staff", routes);
