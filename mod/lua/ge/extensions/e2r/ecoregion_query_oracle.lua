-- Incremental GEOS parity runner. Each step is bounded to avoid a long
-- synchronous query loop on the BeamNG game thread.
local M = {}

local function finite(value)
  return type(value) == 'number' and value == value
      and value > -math.huge and value < math.huge
end

local function validCorpusCases(corpus)
  if not finite(corpus.geometryCases) or corpus.geometryCases < 0
      or corpus.geometryCases % 1 ~= 0
      or corpus.geometryCases ~= #corpus.cases then
    return false
  end
  local entries = 0
  for key in pairs(corpus.cases) do
    if type(key) ~= 'number' or key < 1 or key > corpus.geometryCases
        or key % 1 ~= 0 then return false end
    entries = entries + 1
  end
  if entries ~= corpus.geometryCases then return false end

  for index = 1, corpus.geometryCases do
    local case = corpus.cases[index]
    if type(case) ~= 'table' or type(case.label) ~= 'string'
        or not finite(case.longitude) or case.longitude < -180 or case.longitude > 180
        or not finite(case.latitude) or case.latitude < -90 or case.latitude > 90
        or type(case.candidateFeatureIndices) ~= 'table'
        or type(case.expected) ~= 'table' then
      return false
    end
    local candidateCount, candidateSeen = 0, {}
    for key, featureIndex in pairs(case.candidateFeatureIndices) do
      if type(key) ~= 'number' or key < 1 or key % 1 ~= 0
          or not finite(featureIndex) or featureIndex < 0 or featureIndex % 1 ~= 0
          or candidateSeen[featureIndex] then
        return false
      end
      candidateSeen[featureIndex] = true
      candidateCount = candidateCount + 1
    end
    if candidateCount ~= #case.candidateFeatureIndices then return false end
    local expected = case.expected
    if expected.status == 'resolved' then
      if not finite(expected.ecoId) or expected.ecoId < 1 or expected.ecoId > 65535
          or expected.ecoId % 1 ~= 0 or not finite(expected.featureIndex)
          or expected.featureIndex < 0 or expected.featureIndex % 1 ~= 0 then
        return false
      end
    elseif expected.status == 'ambiguous' or expected.status == 'unresolved' then
      if type(expected.reason) ~= 'string' or expected.reason == '' then return false end
    elseif expected.status ~= 'no_match' then
      return false
    end
    if case.anchorExpectedEcoId ~= nil
        and (not finite(case.anchorExpectedEcoId) or case.anchorExpectedEcoId < 1
          or case.anchorExpectedEcoId > 65535 or case.anchorExpectedEcoId % 1 ~= 0) then
      return false
    end
  end
  return true
end

local function sameResult(actual, expected)
  if type(actual) ~= 'table' or type(expected) ~= 'table'
      or actual.status ~= expected.status then
    return false, 'status_mismatch'
  end
  if expected.status == 'resolved' then
    if actual.ecoId ~= expected.ecoId then return false, 'eco_id_mismatch' end
    if actual.featureIndex ~= expected.featureIndex then return false, 'feature_index_mismatch' end
  elseif expected.status == 'ambiguous' then
    if actual.reason ~= expected.reason then return false, 'ambiguity_reason_mismatch' end
  elseif expected.status == 'unresolved' then
    if actual.reason ~= expected.reason then return false, 'unresolved_reason_mismatch' end
  end
  return true
end

function M.new(resolver, corpus, maxMismatches)
  if type(resolver) ~= 'table' or type(resolver.resolve) ~= 'function'
      or type(corpus) ~= 'table'
      or corpus.format ~= 'earthng-ecoregion-geos-query-corpus'
      or corpus.version ~= 1
      or type(corpus.cases) ~= 'table'
      or type(corpus.candidateMisses) ~= 'table'
      or type(corpus.anchorMismatches) ~= 'table'
      or not validCorpusCases(corpus)
      or corpus.boundsEncoding ~= 'earthng-picodegree-v1'
      or type(corpus.sourceSha256) ~= 'string'
      or corpus.sourceSha256 ~= resolver.sourceSha256
      or resolver.boundsEncoding ~= corpus.boundsEncoding then
    return nil, 'invalid_geos_oracle_inputs'
  end
  maxMismatches = maxMismatches or 100
  if type(maxMismatches) ~= 'number' or maxMismatches < 0
      or maxMismatches > 1000 or maxMismatches % 1 ~= 0 then
    return nil, 'invalid_oracle_mismatch_limit'
  end

  local state = {
    resolver = resolver,
    corpus = corpus,
    nextIndex = 1,
    maxMismatches = maxMismatches,
    total = #corpus.cases,
    passed = 0,
    failed = 0,
    mismatches = {},
    complete = false,
  }

  function state:step(maxCases)
    maxCases = maxCases or 250
    if type(maxCases) ~= 'number' or maxCases < 1
        or maxCases > 1000 or maxCases % 1 ~= 0 then
      return nil, 'invalid_oracle_step_size'
    end
    local lastIndex = math.min(self.total, self.nextIndex + maxCases - 1)
    for index = self.nextIndex, lastIndex do
      local case = self.corpus.cases[index]
      local actual = self.resolver:resolve(case.longitude, case.latitude)
      local matches, reason = sameResult(actual, case.expected)
      if matches and case.anchorExpectedEcoId ~= nil
          and (type(actual) ~= 'table' or actual.status ~= 'resolved'
            or actual.ecoId ~= case.anchorExpectedEcoId) then
        matches, reason = false, 'anchor_eco_id_mismatch'
      end
      if matches then
        self.passed = self.passed + 1
      else
        self.failed = self.failed + 1
        if #self.mismatches < self.maxMismatches then
          self.mismatches[#self.mismatches + 1] = {
            caseIndex = index,
            label = case.label,
            longitude = case.longitude,
            latitude = case.latitude,
            expected = case.expected,
            actual = actual,
            reason = reason,
          }
        end
      end
    end
    self.nextIndex = lastIndex + 1
    self.complete = self.nextIndex > self.total
    return {
      total = self.total,
      processed = self.passed + self.failed,
      passed = self.passed,
      failed = self.failed,
      candidateMisses = #self.corpus.candidateMisses,
      anchorMismatches = #self.corpus.anchorMismatches,
      mismatches = self.mismatches,
      sourceSha256 = self.corpus.sourceSha256,
      seed = self.corpus.seed,
      nextIndex = self.nextIndex,
      complete = self.complete,
      ok = self.complete and self.failed == 0
          and #self.corpus.candidateMisses == 0
          and #self.corpus.anchorMismatches == 0,
    }
  end

  return state
end

return M
