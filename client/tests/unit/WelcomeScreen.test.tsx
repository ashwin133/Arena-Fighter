import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { WelcomeScreen } from "../../src/screens/WelcomeScreen";

describe("WelcomeScreen", () => {
  it("submits typed credentials for login", async () => {
    const authenticate = vi.fn().mockResolvedValue(undefined);
    render(<WelcomeScreen busy={false} error={null} onAuthenticate={authenticate} />);

    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "pilot@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Access phrase"), {
      target: { value: "supersecret" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() => {
      expect(authenticate).toHaveBeenCalledWith("login", "pilot@example.com", "supersecret");
    });
  });

  it("surfaces an authentication error accessibly", () => {
    render(
      <WelcomeScreen busy={false} error="Invalid credentials" onAuthenticate={vi.fn()} />,
    );
    expect(screen.getByRole("status")).toHaveTextContent("Invalid credentials");
  });
});
