import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { LobbyScreen } from "../../src/screens/LobbyScreen";

it("lets players select the trained opponent from the regular lobby", () => {
  const select = vi.fn();
  render(
    <LobbyScreen
      user={{ id: "pilot", email: "pilot@example.org", created_at: "2026-01-01" }}
      lobbies={[{ lobby_id: "agent-duel", label: "Agent Duel", max_players: 2 }]}
      selectedLobbyId="lobby-1"
      joining={false}
      notice={null}
      scores={[]}
      scoresLoading={false}
      onSelectLobby={select}
      onJoin={vi.fn()}
      onLoadScores={vi.fn()}
      onLogout={vi.fn()}
    />,
  );
  fireEvent.click(screen.getByRole("radio", { name: /Agent Duel.*REINFORCE 65K/i }));
  expect(select).toHaveBeenCalledWith("agent-duel");
});
