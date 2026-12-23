-- Shortcodes of the parameter reference. The facts live in parameters.json, so that they are written only once.
--   {{< setting minimum-peak-height >}}   the facts under the heading of a setting
--   {{< settings-list expert >}}          links to all settings of a tier (basic, advanced, expert), page by page
--   {{< settings-list no >}}              links to all settings that do nothing at present

local all, by_slug

local function load()
  if all then return end
  local file = assert(io.open(quarto.project.directory .. "/parameters/parameters.json", "r"))
  all = quarto.json.decode(file:read("a")).settings
  file:close()
  by_slug = {}
  for _, s in ipairs(all) do by_slug[s.slug] = s end
end

local TIER = { basic = "usually needed", advanced = "for special cases", expert = "leave it alone" }

local function text(value)
  return type(value) == "string" and value ~= "" and value or nil
end

local function markdown(s)
  return pandoc.read(s, "markdown").blocks
end

local function projects(list)
  local has, n = {}, 0
  for _, p in ipairs(list) do has[p] = true; n = n + 1 end
  if n == 7 then return "all projects" end
  if n == 6 and not has["GC-MS"] then return "all projects but GC-MS" end
  return table.concat(list, ", ")
end

local function setting(args)
  load()
  local slug = pandoc.utils.stringify(args[1])
  local s = assert(by_slug[slug], "parameters.json has no setting " .. slug)
  local facts = { "[" .. TIER[s.tier] .. "]{.tier .tier-" .. s.tier .. "}" }
  if s.works == "no" then facts[1] = "[does nothing at present]{.tier .tier-none}" end
  local default = "**Default** " .. s.default:gsub("([%[%]])", "\\%1") .. (text(s.unit) and " " .. s.unit or "")
  local other = {}
  for where, value in pairs(s.default_in) do other[#other + 1] = where .. ": " .. value end
  table.sort(other)
  if #other > 0 then default = default .. " (" .. table.concat(other, "; ") .. ")" end
  facts[#facts + 1] = default
  facts[#facts + 1] = "**Shown in** " .. projects(s.projects)
  local source = {}
  if text(s.method_file_key) then
    source[1] = "Method file: `" .. s.method_file_key .. "`" .. (text(s.method_file_note) and " (" .. s.method_file_note:gsub('"', "") .. ")" or "")
  else
    source[1] = "Method file: no key" .. (text(s.method_file_note) and " (" .. s.method_file_note:gsub('"', "") .. ")" or "")
  end
  source[2] = "Since " .. s.since
  if text(s.code) then source[3] = "[Code](https://github.com/systemsomicslab/MsdialWorkbench/blob/master/" .. s.code:gsub(" ", "%%20") .. ")" end
  return pandoc.Div({
    pandoc.Div(markdown(table.concat(facts, " · "))),
    pandoc.Div(markdown(table.concat(source, " · ")), { class = "setting-source" }),
  }, { class = "setting-facts" })
end

local function settings_list(args)
  load()
  local which = pandoc.utils.stringify(args[1])
  local lines, page = {}, nil
  for _, s in ipairs(all) do
    if (which == "no" and s.works == "no") or (which ~= "no" and s.tier == which and s.works ~= "no") then
      local link = "[" .. s.title:gsub("([%[%]])", "\\%1") .. "](" .. s.file .. ".qmd#" .. s.slug .. ")"
      if s.page ~= page then
        lines[#lines + 1] = "- **" .. s.page .. ":** " .. link
        page = s.page
      else
        lines[#lines] = lines[#lines] .. ", " .. link
      end
    end
  end
  return markdown(table.concat(lines, "\n"))
end

return { ["setting"] = setting, ["settings-list"] = settings_list }
