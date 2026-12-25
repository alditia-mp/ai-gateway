variable "alert_email" {
  type = string
}

resource "aws_sns_topic" "alert" {
  name = "ai-gateway-alert"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alert.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

resource "aws_cloudwatch_metric_alarm" "ai_utama" {
  alarm_name          = "ai-utama-gagal"
  namespace           = "AIGateway"
  metric_name         = "AIGagal"
  dimensions          = { Provider = "utama" }
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alert.arn]
}

resource "aws_iam_role_policy" "metrics" {
  name = "gateway-metrics"
  role = aws_iam_role.server.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "cloudwatch:PutMetricData"
      Resource  = "*"
      Condition = { StringEquals = { "cloudwatch:namespace" = "AIGateway" } }
    }]
  })
}