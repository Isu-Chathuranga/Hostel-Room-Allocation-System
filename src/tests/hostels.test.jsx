import { afterEach, expect, test, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import StatusBadge from '../components/StatusBadge.jsx'
import HostelCard, { cardCounts } from '../features/hostels/HostelCard.jsx'

const mahaweli = {
  id: 1,
  code: 'MH',
  name: 'Mahaweli Hall',
  floors: [2],
  summary: {
    room_count: 12,
    physical_beds: 48,
    usable_beds: 44,
    occupied_beds: 29,
    available_beds: 15,
    closed_beds: 4,
    occupancy_percent: 66,
  },
  status_counts: {
    available: 7,
    full: 4,
    maintenance: 1,
  },
}

const emptyHostel = {
  id: 3,
  code: 'NH',
  name: 'North Hall with an Extraordinarily Long Residential Building Name for Mobile Wrapping',
  floors: [],
  summary: {
    room_count: 0,
    physical_beds: 0,
    usable_beds: 0,
    occupied_beds: 0,
    available_beds: 0,
    closed_beds: 0,
    occupancy_percent: null,
  },
  status_counts: {
    available: 0,
    full: 0,
    maintenance: 0,
  },
}

afterEach(() => {
  cleanup()
})

test('hostel cards render MH and an empty hostel with accurate counts and callbacks', () => {
  expect(cardCounts(mahaweli)).toEqual({ free: 15, closedRooms: 1, rooms: 12 })
  expect(cardCounts(emptyHostel)).toEqual({ free: 0, closedRooms: 0, rooms: 0 })

  const onOpen = vi.fn()
  render(
    <div>
      <HostelCard hostel={mahaweli} onOpen={onOpen} />
      <HostelCard hostel={emptyHostel} onOpen={onOpen} />
    </div>
  )

  // MH details: 15 free beds, 1 maintenance/closed room, 12 rooms, 66%
  expect(screen.getByText('Mahaweli Hall')).toBeTruthy()
  expect(screen.getByText('Available')).toBeTruthy()
  expect(screen.getByText(/15 beds free/)).toBeTruthy()
  expect(screen.getByText(/12 rooms · 1 closed · Floor 2/)).toBeTruthy()
  expect(screen.getByText('29 of 44 usable beds filled')).toBeTruthy()
  expect(screen.getByText('66%')).toBeTruthy()

  // Empty hostel details: zeroes stay visible and occupancy displays No usable beds
  expect(screen.getByText(/North Hall/)).toBeTruthy()
  expect(screen.getAllByText(/No rooms/).length).toBeGreaterThan(0)
  expect(screen.getByText(/0 rooms · 0 closed · No floors yet/)).toBeTruthy()
  expect(screen.getByText('No usable beds')).toBeTruthy()

  // Clicking labeled button passes whole hostel object
  fireEvent.click(screen.getByRole('button', { name: 'View rooms in Mahaweli Hall' }))
  expect(onOpen).toHaveBeenCalledTimes(1)
  expect(onOpen).toHaveBeenCalledWith(mahaweli)
})

test('StatusBadge renders Isuru status mapping with badge classes', () => {
  render(
    <div>
      <StatusBadge status="available" />
      <StatusBadge status="maintenance" />
      <StatusBadge status="full" />
      <StatusBadge status="active" />
      <StatusBadge status="ended" />
    </div>
  )
  expect(screen.getByText('Available').className).toBe('badge badge-available')
  expect(screen.getByText('Closed').className).toBe('badge badge-closed')
  expect(screen.getByText('Full').className).toBe('badge badge-full')
  expect(screen.getByText('Active').className).toBe('badge badge-open')
  expect(screen.getByText('Ended').className).toBe('badge badge-neutral')
})
