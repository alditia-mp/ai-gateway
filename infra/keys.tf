variable "api_keys" {
  type      = string
  sensitive = true
}

resource "aws_ssm_parameter" "api_keys" {
  name  = "/ai-gateway/api-keys"
  type  = "SecureString"
  value = var.api_keys
}