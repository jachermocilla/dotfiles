-- Render figure source/credit lines in a small font.
-- Matches  [Source: ...]{.smaller}  or  [...]{.source}  spans, and any paragraph
-- that starts with "Source:" / "Adapted from" / "Credit:".
-- Beamer: \scriptsize.  reveal.js: <span class="source-line"> (styled in reveal-fonts.html).
-- PPTX has no inline styling, so build.sh shrinks these lines with postprocess_pptx.py.

local function is_source_para(inlines)
  local text = pandoc.utils.stringify(inlines)
  return text:match("^%s*Source:") or text:match("^%s*Adapted from") or text:match("^%s*Credit:")
end

local function small(inlines)
  if FORMAT:match("beamer") or FORMAT:match("latex") then
    local out = { pandoc.RawInline("latex", "{\\scriptsize ") }
    for _, x in ipairs(inlines) do table.insert(out, x) end
    table.insert(out, pandoc.RawInline("latex", "}"))
    return out
  elseif FORMAT:match("html") or FORMAT:match("revealjs") then
    return { pandoc.Span(inlines, pandoc.Attr("", {"source-line"})) }
  end
  return inlines
end

function Span(el)
  for _, c in ipairs(el.classes) do
    if c == "smaller" or c == "source" then
      return small(el.content)
    end
  end
end

function Para(el)
  -- a paragraph that is only a source span was already handled by Span()
  if #el.content == 1 and el.content[1].t == "Span" then return nil end
  if is_source_para(el.content) then
    return pandoc.Para(small(el.content))
  end
end
