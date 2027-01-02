// @vitest-environment jsdom

import { describe, it, expect, vi, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import Students from "../features/students/Students.jsx";
import { getStudents } from "../api/housing.js";

vi.mock("../api/housing.js", () => ({
    getStudents: vi.fn(),
    createStudent: vi.fn(),
    getStudent: vi.fn(),
}));

afterEach(() => {
    cleanup();
    vi.clearAllMocks();
});

const account = {
    permissions: ["students.write"],
};

function renderStudents(url = "/students") {
    return render(
        <MemoryRouter initialEntries={[url]}>
            <Students account={account} />
        </MemoryRouter>
    );
}

describe("Students directory", () => {
    it("shows records 43–46 of 46 on page 7", async () => {
        getStudents.mockResolvedValue({
            count: 46,
            results: [
                { id: 43, student_no: "ST-26-043", full_name: "Student 43", current_allocation: null },
                { id: 44, student_no: "ST-26-044", full_name: "Student 44", current_allocation: null },
                { id: 45, student_no: "ST-26-045", full_name: "Student 45", current_allocation: null },
                { id: 46, student_no: "ST-26-046", full_name: "Student 46", current_allocation: null },
            ],
        });

        renderStudents("/students?page=7");

        expect(await screen.findByText("ST-26-043")).toBeTruthy();
        expect(screen.getByText("ST-26-046")).toBeTruthy();

        expect(screen.getByText("Showing 43–46 of 46 records")).toBeTruthy();

        expect(getStudents).toHaveBeenCalledWith(
            {
                q: "",
                page: 7,
                page_size: 7,
                is_active: "true",
            },
            { strict: true }
        );
    });

    it("sends assigned=false when Needs room is selected", async () => {
        getStudents.mockResolvedValue({
            count: 0,
            results: [],
        });

        renderStudents();

        await screen.findByText("No students found");

        fireEvent.change(screen.getByLabelText("Assignment"), {
            target: { value: "false" },
        });

        await waitFor(() => {
            expect(getStudents).toHaveBeenLastCalledWith(
                expect.objectContaining({
                    assigned: "false",
                    page: 1,
                }),
                { strict: true }
            );
        });
    });

    it("shows an error when the backend request fails", async () => {
        getStudents.mockRejectedValue(new Error("Server unavailable"));

        renderStudents();

        expect(await screen.findByText("Server unavailable")).toBeTruthy();
    });

    it("resets pagination to page 1 when search changes", async () => {
        getStudents.mockResolvedValue({
            count: 46,
            results: [],
        });

        renderStudents("/students?page=7");

        await screen.findByText("No students found");

        fireEvent.change(screen.getByLabelText("Search"), {
            target: { value: "Kavya" },
        });

        await waitFor(() => {
            expect(getStudents).toHaveBeenLastCalledWith(
                expect.objectContaining({
                    q: "Kavya",
                    page: 1,
                }),
                { strict: true }
            );
        });
    });

    it("ignores outdated search results", async () => {
        let resolveOld;
        let resolveNew;

        getStudents
            .mockImplementationOnce(
                () => new Promise((resolve) => {
                    resolveOld = resolve;
                })
            )
            .mockImplementationOnce(
                () => new Promise((resolve) => {
                    resolveNew = resolve;
                })
            );

        renderStudents("/students?q=old");

        await waitFor(() => {
            expect(getStudents).toHaveBeenCalledTimes(1);
        });

        fireEvent.change(screen.getByLabelText("Search"), {
            target: { value: "new" },
        });

        await waitFor(() => {
            expect(getStudents).toHaveBeenCalledTimes(2);
        });

        resolveNew({
            count: 1,
            results: [
                {
                    id: 2,
                    student_no: "ST-26-002",
                    full_name: "New Student",
                    current_allocation: null,
                },
            ],
        });

        expect(await screen.findByText("New Student")).toBeTruthy();

        resolveOld({
            count: 1,
            results: [
                {
                    id: 1,
                    student_no: "ST-26-001",
                    full_name: "Old Student",
                    current_allocation: null,
                },
            ],
        });

        await waitFor(() => {
            expect(screen.queryByText("Old Student")).toBeNull();
        });

        expect(screen.getByText("New Student")).toBeTruthy();
    });
});