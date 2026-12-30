// @vitest-environment jsdom

import { describe, it, expect, vi, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor, cleanup } from "@testing-library/react";
import StudentPicker from "../features/students/StudentPicker";
import { getStudents } from "../api/housing";

vi.mock("../api/housing", () => ({
  getStudents: vi.fn(),
}));

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const kavya = {
  id: 42,
  student_no: "ST-26-042",
  full_name: "Kavya Jayasinghe",
  is_active: true,
  current_allocation: null,
};

describe("StudentPicker", () => {
  it("loads active, unassigned students", async () => {
    getStudents.mockResolvedValue({
      count: 1,
      results: [kavya],
    });

    render(<StudentPicker value={null} onSelect={vi.fn()} />);

    expect(await screen.findByText("Kavya Jayasinghe")).toBeTruthy();

    expect(getStudents).toHaveBeenCalledWith({
      q: "",
      page: 1,
      page_size: 7,
      is_active: "true",
      assigned: "false",
    });
  });

  it("passes the complete student object when selected", async () => {
    getStudents.mockResolvedValue({
      count: 1,
      results: [kavya],
    });

    const onSelect = vi.fn();

    render(<StudentPicker value={null} onSelect={onSelect} />);

    const radio = await screen.findByRole("radio");

    fireEvent.click(radio);

    expect(onSelect).toHaveBeenCalledWith(kavya);
  });

  it("distinguishes students with the same name using student numbers", async () => {
    const first = { ...kavya, id: 42 };
    const second = {
      ...kavya,
      id: 43,
      student_no: "ST-26-043",
    };

    getStudents.mockResolvedValue({
      count: 2,
      results: [first, second],
    });

    render(<StudentPicker value={null} onSelect={vi.fn()} />);

    expect(await screen.findByText("ST-26-042")).toBeTruthy();
    expect(screen.getByText("ST-26-043")).toBeTruthy();
  });

  it("shows a loading message", () => {
    getStudents.mockReturnValue(new Promise(() => {}));

    render(<StudentPicker value={null} onSelect={vi.fn()} />);

    expect(screen.getByText("Loading students...")).toBeTruthy();
  });

  it("shows an empty message when no candidates exist", async () => {
    getStudents.mockResolvedValue({
      count: 0,
      results: [],
    });

    render(<StudentPicker value={null} onSelect={vi.fn()} />);

    expect(
      await screen.findByText("No available students found.")
    ).toBeTruthy();
  });
});