import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { fakeBackend, renderWithApi } from '../test/fakeApi'
import { RoadmapHeader } from './RoadmapHeader'

const backend = (name: string | null) => fakeBackend({
  'GET /roadmaps/{id}': () => ({ id: 'r1', goal: 'Ship an AI agent feature', state: 'draft' }),
  'GET /roadmaps/{id}/instructor': () => ({ name, tone: 'balanced' }),
})

describe('the instructor on every roadmap page (T073, US6-4, IN-2)', () => {
  it('names the instructor and the goal', async () => {
    renderWithApi(<RoadmapHeader roadmapId="r1" />, backend('Professor Agenty').api)
    expect(await screen.findByText('Professor Agenty')).toBeInTheDocument()
    expect(screen.getByText('Ship an AI agent feature')).toBeInTheDocument()
  })
  it('shows only the goal until an instructor is chosen', async () => {
    renderWithApi(<RoadmapHeader roadmapId="r1" />, backend(null).api)
    expect(await screen.findByText('Ship an AI agent feature')).toBeInTheDocument()
    expect(screen.queryByText(/professor/i)).not.toBeInTheDocument()
  })
})
