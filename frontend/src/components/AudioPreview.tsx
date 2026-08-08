import type { TrackResponse } from '../api/types'
import TrackPlayer from './TrackPlayer'

/** @deprecated use TrackPlayer */
export default function AudioPreview({ track }: { track: TrackResponse }) {
  return <TrackPlayer track={track} compact />
}
