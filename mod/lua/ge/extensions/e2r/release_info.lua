-- Increment the integer build ID by one for every subsequent NextGen build.
-- Keep install.py's EXPECTED_BUILD_ID in sync so the installer verifies the exact build.
return {
  version = '1',
  build = '1',
}
