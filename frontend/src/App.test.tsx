import "@testing-library/jest-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";

describe("OmniFlow App", () => {
  it("renders authentication workspace gate when unauthenticated", () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <App />
      </QueryClientProvider>
    );
    expect(screen.getByText(/OmniFlow \(MetaOS\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Create Workspace/i)).toBeInTheDocument();
  });
});
