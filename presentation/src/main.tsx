import { createRoot } from "react-dom/client";
import "maplibre-gl/dist/maplibre-gl.css";
import "../../shared/design/tokens.css";
import "../../shared/design/components.css";
import "./deck.css";
import { Deck } from "./Deck";

createRoot(document.getElementById("root")!).render(<Deck />);
