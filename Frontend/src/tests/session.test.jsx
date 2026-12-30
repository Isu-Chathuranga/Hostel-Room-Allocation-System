// @vitest-environment jsdom
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import React, { act } from "react";
import { createRoot } from "react-dom/client";

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const request = vi.fn();
const resetSession = vi.fn();

vi.mock("../api/client.js", () => ({
  request: (...args) => request(...args),
  resetSession: (...args) => resetSession(...args),
}));

import { useSession } from "../hooks/useSession.js";

let container;
let root;

function render(ui) {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  act(() => {
    root.render(ui);
  });
}

function text() {
  return container.textContent;
}

async function flush() {
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
  });
}

function Harness() {
  const session = useSession();
  return (
    <div>
      <div data-testid="phase">{session.phase}</div>
      <div data-testid="username">{session.account?.username || ""}</div>
      <div data-testid="role">{session.account?.role || ""}</div>
      <button onClick={() => session.login("warden", "pass12345").catch(() => {})}>login</button>
      <button onClick={() => session.logout().catch(() => {})}>logout</button>
      <button onClick={() => session.retry().catch(() => {})}>retry</button>
    </div>
  );
}

beforeEach(() => {
  request.mockReset();
  resetSession.mockReset();
});

afterEach(() => {
  if (root) {
    act(() => root.unmount());
  }
  if (container) container.remove();
  container = null;
  root = null;
});

test("session bootstrap and login", async () => {
  request.mockRejectedValueOnce({ status: 401, payload: { code: "unauthenticated" } });
  render(React.createElement(Harness));
  await flush();
  expect(text()).toContain("anonymous");
  expect(text()).not.toContain("warden");

  request.mockReset();
  resetSession.mockReset();
  act(() => root.unmount());
  container.remove();

  request.mockRejectedValueOnce(new Error("Network error. Check your connection."));
  render(React.createElement(Harness));
  await flush();
  expect(text()).toContain("unavailable");

  request.mockReset();
  resetSession.mockReset();
  act(() => root.unmount());
  container.remove();

  request.mockRejectedValueOnce({ status: 401, payload: { code: "unauthenticated" } });
  render(React.createElement(Harness));
  await flush();
  expect(text()).toContain("anonymous");

  request.mockResolvedValueOnce({
    id: 9,
    username: "warden",
    display_name: "N. Perera",
    role: "Warden",
    permissions: ["housing.read", "students.write", "allocations.write"],
  });
  await act(async () => {
    container.querySelectorAll("button")[0].click();
    await Promise.resolve();
    await Promise.resolve();
  });
  expect(text()).toContain("ready");
  expect(text()).toContain("warden");
  expect(text()).toContain("Warden");

  request.mockResolvedValueOnce({});
  await act(async () => {
    container.querySelectorAll("button")[1].click();
    await Promise.resolve();
    await Promise.resolve();
  });
  expect(text()).toContain("anonymous");
  expect(text()).not.toContain("N. Perera");
  expect(resetSession).toHaveBeenCalled();
});
