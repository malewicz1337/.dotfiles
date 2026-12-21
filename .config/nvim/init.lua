require("malewicz.core")
require("malewicz.lazy")

ColorMyPensils()

local augroup = vim.api.nvim_create_augroup
local autocmd = vim.api.nvim_create_autocmd
local yank_group = augroup("HighlightYank", {})

vim.filetype.add({
	extension = {
		templ = "templ",
	},
})

autocmd("TextYankPost", {
	group = yank_group,
	pattern = "*",
	callback = function()
		vim.hl.hl_op({ timeout = 120 })
	end,
})

vim.api.nvim_create_user_command("Stock", function(opts)
	local api_key = vim.env.FINNHUB_API_KEY
	if not api_key or api_key == "" then
		vim.notify("Set FINNHUB_API_KEY before using :Stock", vim.log.levels.WARN)
		return
	end

	local symbol = opts.args ~= "" and opts.args or "PEN"
	local buf = vim.api.nvim_create_buf(false, true)
	vim.bo[buf].bufhidden = "wipe"

	local width = 40
	local height = 5
	local row = math.floor((vim.o.lines - height) / 2)
	local col = math.floor((vim.o.columns - width) / 2)

	local win = vim.api.nvim_open_win(buf, false, {
		relative = "editor",
		width = width,
		height = height,
		row = row,
		col = col,
		style = "minimal",
		border = "rounded",
		title = " Stock Price: " .. symbol .. " ",
		title_pos = "center",
		focusable = false,
	})

	vim.defer_fn(function()
		if vim.api.nvim_win_is_valid(win) then
			vim.api.nvim_win_close(win, true)
		end
	end, 5000)

	vim.system({
		"curl",
		"-fsG",
		"-A",
		"Mozilla/5.0",
		"--data-urlencode",
		"symbol=" .. symbol,
		"--data-urlencode",
		"token@-",
		"https://finnhub.io/api/v1/quote",
	}, { stdin = api_key, timeout = 5000 }, vim.schedule_wrap(function(result)
		if not vim.api.nvim_win_is_valid(win) then
			return
		end

		local ok, quote = pcall(vim.json.decode, result.stdout)
		if result.code ~= 0 or not ok or type(quote) ~= "table" or not quote.c or quote.c == 0 then
			vim.api.nvim_buf_set_lines(buf, 0, -1, false, { "", "  Error: Check symbol, key or network." })
			return
		end

		vim.api.nvim_buf_set_lines(buf, 0, -1, false, {
			"",
			"  Current:    $" .. quote.c,
			"  Prev Close: $" .. (quote.pc or 0),
			string.format("  Change:     %+.2f%%", quote.dp or 0),
		})
	end))
end, { nargs = "?" })
