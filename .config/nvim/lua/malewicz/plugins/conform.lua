return {
	"stevearc/conform.nvim",
	opts = {},
	config = function()
		require("conform").setup({
			formatters = {
				csharpier = {
					command = function()
						if vim.fn.executable("csharpier") == 1 then
							return "csharpier"
						end
						return vim.fn.expand("~/.dotnet/tools/csharpier")
					end,
					args = { "format", "--stdin-path", "$FILENAME" },
				},
				golines = {
					prepend_args = { "-m", "80" },
				},
			},
			formatters_by_ft = {
				c = { "clang-format" },
				lua = { "stylua" },
				go = { "golines", "goimports", "gofmt" },
				rust = { "rustfmt", lsp_format = "fallback" },
				cs = { "csharpier" },
				elixir = { "mix" },
				zig = { "zigfmt" },
				haskell = { "ormolu" },

				typescript = { "biome", "prettier", "eslint_d", stop_after_first = true },
				typescriptreact = { "biome", "prettier", "eslint_d", stop_after_first = true },
				javascript = { "biome", "prettier", "eslint_d", stop_after_first = true },
				javascriptreact = { "biome", "prettier", "eslint_d", stop_after_first = true },
				css = { "biome", "prettier", stop_after_first = true },
				svelte = { "biome", "prettier", stop_after_first = true },

				json = { "biome", "prettier", stop_after_first = true },
				yaml = { "prettier" },

				bash = { "shfmt" },
				sh = { "shfmt" },
			},
			format_on_save = {
				lsp_format = "fallback",
				timeout_ms = 3000,
			},
		})
	end,
}
