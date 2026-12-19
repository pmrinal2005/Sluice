import { createRoot } from "react-dom/client";
import "../src/app/globals.css";
import Console from "./Console";
import "./console.css";
createRoot(document.getElementById("root")!).render(<Console valid online />);
