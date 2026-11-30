"""Timeline data model: source, speakers, tracks, segments.

Pure Python core -- no Textual imports here. 
All timing values are strict ints in samples at the 
canonical rate (SAMPLE_RATE); seconds appear only at the edges 
(UI display, export, etc.). Fades are stored as edit intent (curve + duration) 
and are baked into audio only at render time, 
so every edit stays non-destructive and re-editable.
"""

from bisect import bisect_left
from enum import Enum
from typing import Self
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator


SAMPLE_RATE = 48_000 # canonical rate all sample math assumes this 

def new_id() -> str:
  """Short unique id for a source, speaker, track or segment."""
  return uuid4().hex[:8]

class FadeCurve(str, Enum):
  """Crossfade shapes. The renderer turns these into amplitude ramps."""

  LINEAR = "linear"
  EQUAL_POWER = "equal_power"

class Fade(BaseModel):
  """Fade intent at one edge of a segment. Contains no audio."""

  model_config = ConfigDict(frozen=True, extra="forbid")

  duration: StrictInt = Field(gt=0) #samples 
  curve: FadeCurve = FadeCurve.LINEAR


class WordSpan(BaseModel):
  """One recognized word: its text and its span in SOURCE samples.
  
  Source coordiates (same origin as Segment.source_start) so word spans
  stays valid when the segment moves on the timeline. A batch ASR pass
  fills these at import; VoiceCraft (008) uses them to target edits.
  """

  model_config = ConfigDict(frozen=True, extra="forbid")

  text: str 
  source_start: StrictInt = Field(ge=0) 
  source_end: StrictInt = Field(gt=0)

  @model_validator(mode="after")
  def _not_inverted(self) -> Self: 
    if self.source_end < self.source_start:
      raise ValueError(
        f"WordSpan source_end {self.source_end} < source_start {self.source_start}"
      )
    return self

class AudioSource(BaseModel):
  """One imported recording. Segments slice into it by sample position."""

  model_config = ConfigDict(frozen=True, extra="forbid")

  id: str
  path: str 
  sample_rate: StrictInt = SAMPLE_RATE
  channels: StrictInt = 2


class Speaker(BaseModel):
  """A voice in the project. Identity is the id; name and color are display metadata used by the TUI."""

  model_config = ConfigDict(frozen=True, extra="forbid")

  id: str
  name: str
  color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")

class Segment(BaseModel):
  """A slice of a source recording, placed on a track at a given timeline position.
  
  Position on the timeline is timeline_start; length is the source slice length, so the timeline_end == timeline_start + (source_end - source_start). Fades are stored as edit intent, and are baked into audio only at render time. Word spans are stored in source coordinates so they stay valid when the segment moves on the timeline.
  Speaker and source are stable ids resolved against the owning Timeline.
  """

  model_config = ConfigDict(frozen=True, extra="forbid")

  id: str
  source_id: str
  speaker_id: str
  source_start: StrictInt = Field(ge=0) 
  source_end: StrictInt
  timeline_start: StrictInt = Field(ge=0)
  fade_in: Fade | None = None
  fade_out: Fade | None = None
  transcript: str | None = None
  words: list[WordSpan] | None = None

  